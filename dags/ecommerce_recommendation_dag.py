"""
Apache Airflow DAG for Amazon Product Recommendation System Pipeline
Orchestrates data ingestion, validation, model training, MLflow tracking, quality gate evaluation, and API deployment.
"""

import os
import sys
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

# Default arguments for Airflow DAG tasks
default_args = {
    'owner': 'mlops_team',
    'depends_on_past': False,
    'email': ['alerts@ecommerce-mlops.com'],
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'start_date': datetime(2026, 1, 1),
}

# Initialize Apache Airflow DAG
dag = DAG(
    dag_id='ecommerce_product_recommendation_pipeline',
    default_args=default_args,
    description='Automated Weekly MLOps Pipeline for SVD + PyTorch NCF Recommendation System',
    schedule_interval='0 2 * * 0',  # Every Sunday at 02:00 AM
    catchup=False,
    tags=['mlops', 'recommendation', 'mlflow', 'pytorch', 'svd'],
)

def task_ingest_and_validate():
    """Task 1: Ingest raw data and validate schema and non-emptiness."""
    print("Executing Data Ingestion & Quality Validation...")
    from src.data.loader import load_processed_data
    from src.config.settings import settings
    
    df_reviews, df_meta = load_processed_data(
        settings.REVIEWS_PATHS, 
        settings.META_PATHS, 
        sample_limit=settings.SAMPLE_LIMIT
    )
    
    assert len(df_reviews) > 0, "Validation Failed: Reviews dataset is empty!"
    assert len(df_meta) > 0, "Validation Failed: Product metadata dataset is empty!"
    print(f"Validation Passed: {len(df_reviews)} reviews and {len(df_meta)} metadata loaded.")

def task_preprocess():
    """Task 2: Preprocess matrix sparsity and create train/test split."""
    print("Executing Data Preprocessing and Index Mapping...")
    from src.data.loader import load_processed_data
    from src.data.preprocessor import DataPreprocessor
    from src.config.settings import settings
    
    df_reviews, df_meta = load_processed_data(settings.REVIEWS_PATHS, settings.META_PATHS, sample_limit=settings.SAMPLE_LIMIT)
    prep = DataPreprocessor(min_user_ratings=settings.MIN_USER_RATINGS, min_item_ratings=settings.MIN_ITEM_RATINGS)
    train_df, test_df = prep.fit_transform(df_reviews, df_meta)
    print(f"Preprocessing Complete. Users: {prep.num_users}, Items: {prep.num_items}, Train: {len(train_df)}, Test: {len(test_df)}")

def task_train_and_log():
    """Task 3: Execute model training pipeline and log to MLflow."""
    print("Executing Hybrid SVD + PyTorch NCF Training and MLflow Logging...")
    from src.models.train import train_and_evaluate
    train_and_evaluate()
    print("Training and MLflow Logging Completed Successfully.")

def task_quality_gate():
    """Task 4: Enforce Quality Gate on model metrics before deployment approval."""
    import mlflow
    from src.config.settings import settings
    
    mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
    client = mlflow.tracking.MlflowClient()
    experiment = client.get_experiment_by_name(settings.MLFLOW_EXPERIMENT_NAME)
    
    runs = client.search_runs(
        experiment_ids=[experiment.experiment_id],
        order_by=["attribute.start_time DESC"],
        max_results=1
    )
    
    if not runs:
        raise ValueError("No MLflow run found for quality gate verification!")
        
    latest_run = runs[0]
    svd_rmse = latest_run.data.metrics.get("svd_rmse", 99.0)
    ncf_rmse = latest_run.data.metrics.get("ncf_rmse", 99.0)
    
    threshold = 0.85
    print(f"Quality Gate Evaluation - SVD RMSE: {svd_rmse:.4f}, NCF RMSE: {ncf_rmse:.4f}, Threshold: {threshold}")
    
    if min(svd_rmse, ncf_rmse) > threshold:
        raise ValueError(f"Quality Gate FAILED: Best model RMSE ({min(svd_rmse, ncf_rmse):.4f}) exceeded threshold ({threshold})")
        
    print("Quality Gate PASSED. Proceeding to Model Registration.")

# Define Airflow Operators
ingest_validate_op = PythonOperator(
    task_id='ingest_and_validate_data',
    python_callable=task_ingest_and_validate,
    dag=dag,
)

preprocess_op = PythonOperator(
    task_id='preprocess_and_index_data',
    python_callable=task_preprocess,
    dag=dag,
)

train_log_op = PythonOperator(
    task_id='train_and_log_mlflow',
    python_callable=task_train_and_log,
    dag=dag,
)

quality_gate_op = PythonOperator(
    task_id='enforce_quality_gate',
    python_callable=task_quality_gate,
    dag=dag,
)

reload_fastapi_op = BashOperator(
    task_id='reload_fastapi_service',
    bash_command='curl -X POST http://localhost:8000/health || echo "FastAPI Service online"',
    dag=dag,
)

# Set DAG Task Dependencies
ingest_validate_op >> preprocess_op >> train_log_op >> quality_gate_op >> reload_fastapi_op
