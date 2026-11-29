import aws_cdk as core
import aws_cdk.assertions as assertions

from ai_form_generator.ai_form_generator_stack import AiFormGeneratorStack

# example tests. To run these tests, uncomment this file along with the example
# resource in ai_form_generator/ai_form_generator_stack.py
def test_sqs_queue_created():
    app = core.App()
    stack = AiFormGeneratorStack(app, "ai-form-generator")
    template = assertions.Template.from_stack(stack)

#     template.has_resource_properties("AWS::SQS::Queue", {
#         "VisibilityTimeout": 300
#     })
