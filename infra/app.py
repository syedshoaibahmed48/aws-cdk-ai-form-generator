#!/usr/bin/env python3
import os

import aws_cdk as cdk

from ai_form_generator.ai_form_generator_stack import AiFormGeneratorStack


app = cdk.App()

AiFormGeneratorStack(app, "AiFormGeneratorStack",
    env=cdk.Environment(account=os.getenv('CDK_DEFAULT_ACCOUNT'), region=os.getenv('CDK_DEFAULT_REGION')),
)

app.synth()
