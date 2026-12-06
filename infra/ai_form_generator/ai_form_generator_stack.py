from pathlib import Path

from aws_cdk import (
    Stack,
    aws_s3 as s3,
    aws_s3_deployment as s3deploy,
    CfnOutput,
    RemovalPolicy,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_dynamodb as dynamodb
)
from constructs import Construct

class AiFormGeneratorStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # S3 bucket
        bucket = s3.Bucket(self, "AIFormGeneratorFrontendSiteBucket",
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True                   
        )

        # Locate frontend/dist relative to this stack file
        project_root = Path(__file__).resolve().parents[2]
        frontend_dist = project_root / "frontend" / "dist"

        # /forms, /form/abc etc. are React routes, not files in S3, so a direct visit fails unless we serve index.html.
        # Serve index.html for all React routes (no file extension);
        # leave real files like .js/.css alone.
        spa_route_rewrite_function = cloudfront.Function(self, "SPARouteRewriteFunction",
            runtime=cloudfront.FunctionRuntime.JS_2_0,
            code=cloudfront.FunctionCode.from_inline("""
function handler(event) {
  var request = event.request;
  var lastSegment = request.uri.split('/').pop();
  if (lastSegment.indexOf('.') === -1) {
    request.uri = '/index.html';
  }
  return request;
}
""")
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
            default_root_object="index.html"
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

        # Cloud formation Outputs
        CfnOutput(self, "SiteUrl", value=distribution.domain_name)