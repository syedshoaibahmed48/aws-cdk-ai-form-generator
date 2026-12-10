import json
from pathlib import Path

from aws_cdk import (
    Stack,
    aws_s3 as s3,
    aws_s3_deployment as s3deploy,
    CfnOutput,
    RemovalPolicy,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_dynamodb as dynamodb,
    aws_lambda as lambda_,
    aws_logs as logs,
    aws_apigatewayv2 as apigwv2,
    aws_apigatewayv2_integrations as apigwv2_integrations,
    Fn,
    Duration,
    triggers,
    aws_iam as iam
)
from constructs import Construct

class AiFormGeneratorStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Locate frontend/dist, backend relative to this stack file
        project_root = Path(__file__).resolve().parents[2]
        frontend_dist = project_root / "frontend" / "dist"
        backend_dir = project_root / "backend" 
        spa_route_rewrite_fn_code = project_root / "infra" / "cloudfront_functions" / "spa_route_rewrite.js"

        # Model used for form generation: Amazon Nova 2 Lite through its global inference profile.
        # Found good enough in proof-of-concept testing. Change both lines together if you switch models.
        AI_MODEL_ID = "global.amazon.nova-2-lite-v1:0"   # what the handler calls (the inference profile)
        AI_BASE_MODEL_ID = "amazon.nova-2-lite-v1:0"     # the model behind it, used in the IAM policy

        # S3 bucket
        bucket = s3.Bucket(self, "AIFormGeneratorFrontendSiteBucket",
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True                   
        )

        # API Gateway (HTTP API)
        api =  apigwv2.HttpApi(self, "AIFormGeneratorAPI")

        # /forms, /form/abc etc. are React routes, not files in S3, so a direct visit fails unless we serve index.html.
        # Serve index.html for all React routes (no file extension);
        # leave real files like .js/.css alone.
        spa_route_rewrite_function = cloudfront.Function(self, "SPARouteRewriteFunction",
            runtime=cloudfront.FunctionRuntime.JS_2_0,
            code=cloudfront.FunctionCode.from_file(file_path=str(spa_route_rewrite_fn_code))
        )

        # CloudFront Distribution
        distribution = cloudfront.Distribution(self, "AIFormGeneratorFrontendSiteDistribution",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3BucketOrigin.with_origin_access_control(bucket),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                function_associations=[
                    cloudfront.FunctionAssociation(
                        function=spa_route_rewrite_function,
                        event_type=cloudfront.FunctionEventType.VIEWER_REQUEST
                    )
                ]
            ),
            default_root_object="index.html",
            additional_behaviors={
                "/api/*": cloudfront.BehaviorOptions(
                    origin=origins.HttpOrigin(Fn.select(2, Fn.split("/", api.api_endpoint))),
                    viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                    allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
                    cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
                    origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER_EXCEPT_HOST_HEADER
                )
            }
        )

        # Upload FE /dist to s3 bucket
        s3deploy.BucketDeployment(self, "DeployReactFrontend",
            sources=[s3deploy.Source.asset(str(frontend_dist))],
            destination_bucket=bucket,
            prune=True, # to delete files no longer in /dist during stack update
            distribution=distribution,
            distribution_paths=["/*"]
        )

        # DynamoDB Table to store users, forms and responses
        table = dynamodb.TableV2(self, "AIFormGeneratorDB",
            partition_key=dynamodb.Attribute(name="pk", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="sk", type=dynamodb.AttributeType.STRING),
            billing=dynamodb.Billing.on_demand(),
            global_secondary_indexes=[dynamodb.GlobalSecondaryIndexPropsV2(
                index_name="forms-by-created-at",
                partition_key=dynamodb.Attribute(name="gsi1pk", type=dynamodb.AttributeType.STRING),
                sort_key=dynamodb.Attribute(name="gsi1sk", type=dynamodb.AttributeType.STRING)
            )],
            removal_policy=RemovalPolicy.DESTROY
        )

        # lambda func to seed sample forms and responese to empty dynamodb table
        seed_log_group = logs.LogGroup(self, "SeedFnLogGroup",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY
        )
        seed_trigger = triggers.TriggerFunction(self, "SeedFn",
            runtime=lambda_.Runtime.PYTHON_3_13,
            handler="seed.handler.handler",
            code=lambda_.Code.from_asset(str(backend_dir)),
            timeout=Duration.seconds(30),
            log_group=seed_log_group,
            environment={"TABLE_NAME": table.table_name},
            execute_after=[table]
        )
        table.grant_read_write_data(seed_trigger)

        # lambda func to handle admin requests i.e.. signup/signin and create, list, delete forms
        admin_log_group = logs.LogGroup(self, "AdminFnLogGroup",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY
        )
        admin_fn = lambda_.Function(self, "AdminFn",
            runtime=lambda_.Runtime.PYTHON_3_13,
            handler="admin.handler.handler",
            code=lambda_.Code.from_asset(str(backend_dir)),
            timeout=Duration.seconds(10),
            log_group=admin_log_group,
            environment={"TABLE_NAME": table.table_name}
        )
        # Admin reads, writes and deletes items, and queries the index. This grant covers the index too.
        table.grant_read_write_data(admin_fn)
        admin_integration = apigwv2_integrations.HttpLambdaIntegration("AdminFnIntegration", admin_fn)
        api.add_routes(path="/api/users", methods=[apigwv2.HttpMethod.POST], integration=admin_integration)
        api.add_routes(path="/api/forms/{id}/responses", methods=[apigwv2.HttpMethod.GET], integration=admin_integration)
        api.add_routes(path="/api/forms/{id}", methods=[apigwv2.HttpMethod.DELETE], integration=admin_integration)
        api.add_routes(path="/api/forms", methods=[apigwv2.HttpMethod.GET, apigwv2.HttpMethod.POST], integration=admin_integration)

        # lambda func to handle generate form requests
        ai_log_group = logs.LogGroup(self, "AiFnLogGroup",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY
        )
        ai_fn = lambda_.Function(self, "AiFn",
            runtime=lambda_.Runtime.PYTHON_3_13,
            handler="ai.handler.handler",
            code=lambda_.Code.from_asset(str(backend_dir)),
            timeout=Duration.seconds(28),
            log_group=ai_log_group,
            environment={
                "TABLE_NAME": table.table_name,
                "MODEL_ID": AI_MODEL_ID,
            }
        )
        # Only looks up the signed-in user
        table.grant(ai_fn, "dynamodb:GetItem")
        # A global profile needs the profile ARN, the model in this region, and the global model ARN
        ai_fn.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel"],
            resources=[
                f"arn:aws:bedrock:{self.region}:{self.account}:inference-profile/{AI_MODEL_ID}",
                f"arn:aws:bedrock:*::foundation-model/{AI_BASE_MODEL_ID}",
                f"arn:aws:bedrock:::foundation-model/{AI_BASE_MODEL_ID}",
            ]
        ))
        ai_integration = apigwv2_integrations.HttpLambdaIntegration("AiFnIntegration", ai_fn)
        api.add_routes(path="/api/forms/generate", methods=[apigwv2.HttpMethod.POST], integration=ai_integration)

        # Cloud formation Outputs
        CfnOutput(self, "SiteUrl", value=distribution.domain_name)