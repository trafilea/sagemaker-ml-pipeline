"""
SageMaker Pipeline Definition
Full native SageMaker ML Pipeline with Processing, Training, and Model Deployment
"""
import boto3
import sagemaker
from sagemaker.workflow.pipeline import Pipeline
from sagemaker.workflow.steps import ProcessingStep, TrainingStep, CreateModelStep
from sagemaker.workflow.step_collections import RegisterModel
from sagemaker.workflow.conditions import ConditionLessThanOrEqualTo
from sagemaker.workflow.condition_step import ConditionStep
from sagemaker.workflow.functions import JsonGet
from sagemaker.workflow.parameters import (
    ParameterInteger,
    ParameterString,
    ParameterFloat,
)
from sagemaker.workflow.pipeline_context import PipelineSession
from sagemaker.processing import ProcessingInput, ProcessingOutput
from sagemaker.sklearn.processing import SKLearnProcessor
from sagemaker.sklearn.estimator import SKLearn
from sagemaker.model import Model
from sagemaker.inputs import TrainingInput
from sagemaker.model_metrics import MetricsSource, ModelMetrics
import os

def get_pipeline(
    region,
    sagemaker_project_name=None,
    role=None,
    default_bucket=None,
    model_package_group_name="TrafileaMLModelGroup",
    pipeline_name="TrafileaSageMakerPipeline",
    base_job_prefix="trafilea-ml",
    processing_instance_type="ml.m5.xlarge",
    training_instance_type="ml.m5.xlarge",
):
    """Gets a SageMaker ML Pipeline instance working with on data preprocessing,
    model training, model evaluation, and conditional model registration.

    Args:
        region: AWS region to create the pipeline
        role: IAM role to create the pipeline with
        default_bucket: the bucket to use for storing the artifacts

    Returns:
        an instance of a pipeline
    """
    sagemaker_session = PipelineSession()
    
    if role is None:
        role = sagemaker.session.get_execution_role(sagemaker_session)

    if default_bucket is None:
        default_bucket = sagemaker_session.default_bucket()

    # Parameters for pipeline execution
    processing_instance_count = ParameterInteger(name="ProcessingInstanceCount", default_value=1)
    model_approval_status = ParameterString(
        name="ModelApprovalStatus", default_value="PendingManualApproval"
    )
    input_data = ParameterString(
        name="InputDataUrl",
        default_value=f"s3://{default_bucket}/trafilea-ml/input-data",
    )
    batch_data = ParameterString(
        name="BatchData",
        default_value=f"s3://{default_bucket}/trafilea-ml/batch-transform",
    )
    mse_threshold = ParameterFloat(name="MseThreshold", default_value=6.0)

    # Processing step for feature engineering
    sklearn_processor = SKLearnProcessor(
        framework_version="1.0-1",
        instance_type=processing_instance_type,
        instance_count=processing_instance_count,
        base_job_name=f"{base_job_prefix}/sklearn-processor",
        sagemaker_session=sagemaker_session,
        role=role,
    )
    
    step_process = ProcessingStep(
        name="PreprocessTrafileaData",
        processor=sklearn_processor,
        inputs=[
            ProcessingInput(source=input_data, destination="/opt/ml/processing/input"),
        ],
        outputs=[
            ProcessingOutput(output_name="train", source="/opt/ml/processing/train"),
            ProcessingOutput(output_name="validation", source="/opt/ml/processing/validation"),
            ProcessingOutput(output_name="test", source="/opt/ml/processing/test"),
        ],
        code=os.path.join("src/preprocessing", "preprocess.py"),
        job_arguments=["--input-data", "/opt/ml/processing/input"],
    )

    # Training step
    model_path = f"s3://{default_bucket}/{base_job_prefix}/TrafileaTrain"
    
    sklearn_estimator = SKLearn(
        entry_point=os.path.join("src/training", "train.py"),
        framework_version="1.0-1",
        instance_type=training_instance_type,
        sagemaker_session=sagemaker_session,
        role=role,
        output_path=model_path,
        base_job_name=f"{base_job_prefix}/sklearn-training",
    )
    
    step_train = TrainingStep(
        name="TrainTrafileaModel",
        estimator=sklearn_estimator,
        inputs={
            "train": TrainingInput(
                s3_data=step_process.properties.ProcessingOutputs["train"].S3Output.S3Uri,
                content_type="text/csv",
            ),
            "validation": TrainingInput(
                s3_data=step_process.properties.ProcessingOutputs["validation"].S3Output.S3Uri,
                content_type="text/csv",
            ),
        },
    )

    # Model evaluation step
    script_eval = SKLearnProcessor(
        framework_version="1.0-1",
        instance_type=processing_instance_type,
        instance_count=1,
        base_job_name=f"{base_job_prefix}/script-eval",
        sagemaker_session=sagemaker_session,
        role=role,
    )
    
    evaluation_report = ProcessingOutput(
        output_name="evaluation", source="/opt/ml/processing/evaluation"
    )
    
    step_eval = ProcessingStep(
        name="EvaluateTrafileaModel",
        processor=script_eval,
        inputs=[
            ProcessingInput(
                source=step_train.properties.ModelArtifacts.S3ModelArtifacts,
                destination="/opt/ml/processing/model",
            ),
            ProcessingInput(
                source=step_process.properties.ProcessingOutputs["test"].S3Output.S3Uri,
                destination="/opt/ml/processing/test",
            ),
        ],
        outputs=[evaluation_report],
        code=os.path.join("src/evaluation", "evaluate.py"),
    )

    # Model metrics for registration
    model_metrics = ModelMetrics(
        model_statistics=MetricsSource(
            s3_uri="{}/evaluation.json".format(
                step_eval.arguments["ProcessingOutputConfig"]["Outputs"][0]["S3Output"]["S3Uri"]
            ),
            content_type="application/json"
        )
    )

    # Create model step
    model = Model(
        image_uri=sklearn_estimator.training_image_uri(),
        model_data=step_train.properties.ModelArtifacts.S3ModelArtifacts,
        sagemaker_session=sagemaker_session,
        role=role,
    )
    
    step_create_model = CreateModelStep(
        name="CreateTrafileaModel",
        model=model,
        inputs=sagemaker.inputs.CreateModelInput(
            instance_type="ml.m5.large",
            accelerator_type="ml.eia1.medium",
        ),
    )

    # Register model step that will be conditionally executed
    step_register = RegisterModel(
        name="RegisterTrafileaModel",
        estimator=sklearn_estimator,
        model_data=step_train.properties.ModelArtifacts.S3ModelArtifacts,
        content_types=["text/csv"],
        response_types=["text/csv"],
        inference_instances=["ml.t2.medium", "ml.m5.large"],
        transform_instances=["ml.m5.large"],
        model_package_group_name=model_package_group_name,
        approval_status=model_approval_status,
        model_metrics=model_metrics,
    )

    # Condition step for evaluating model quality and branching execution
    cond_lte = ConditionLessThanOrEqualTo(
        left=JsonGet(
            step_name=step_eval.name,
            property_file="evaluation.json",
            json_path="mse"
        ),
        right=mse_threshold,
    )
    
    step_cond = ConditionStep(
        name="CheckMseEvaluation",
        conditions=[cond_lte],
        if_steps=[step_register, step_create_model],
        else_steps=[],
    )

    # Pipeline instance
    pipeline = Pipeline(
        name=pipeline_name,
        parameters=[
            processing_instance_count,
            model_approval_status,
            input_data,
            batch_data,
            mse_threshold,
        ],
        steps=[step_process, step_train, step_eval, step_cond],
        sagemaker_session=sagemaker_session,
    )
    
    return pipeline
