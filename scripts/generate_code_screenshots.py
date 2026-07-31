"""
Script to generate dark-mode IDE code screenshot images for Assignment 2.
"""

import os
from pygments import highlight
from pygments.lexers import PythonLexer, DockerLexer
from pygments.formatters import ImageFormatter
from PIL import Image, ImageDraw, ImageFont

def render_styled_code_screenshot(code_text, filename, title="Code Snippet", lexer=PythonLexer()):
    # Step 1: Render raw code with Pygments ImageFormatter
    formatter = ImageFormatter(
        style='monokai',
        line_numbers=True,
        font_size=15,
        line_pad=4,
        image_pad=12
    )
    img_data = highlight(code_text, lexer, formatter)
    
    # Save temp raw image
    temp_path = f"temp_{filename}"
    with open(temp_path, "wb") as f:
        f.write(img_data)
        
    raw_img = Image.open(temp_path)
    
    # Step 2: Create elegant IDE window frame
    margin_top = 40
    margin_sides = 16
    margin_bottom = 16
    
    window_width = raw_img.width + (margin_sides * 2)
    window_height = raw_img.height + margin_top + margin_bottom
    
    # Background canvas (#181825 - Catppuccin / VS Code Dark)
    canvas = Image.new("RGB", (window_width, window_height), color=(24, 24, 37))
    draw = ImageDraw.Draw(canvas)
    
    # Draw Window Header (#1e1e2e)
    draw.rectangle([0, 0, window_width, margin_top], fill=(30, 30, 46))
    
    # Draw Window Control Dots (Red, Yellow, Green)
    dots = [(18, 20, (255, 95, 86)), (36, 20, (255, 189, 46)), (54, 20, (39, 201, 63))]
    for x, y, color in dots:
        draw.ellipse([x-6, y-6, x+6, y+6], fill=color)
        
    # Draw Title text
    try:
        font = ImageFont.truetype("arial.ttf", 13)
    except Exception:
        font = ImageFont.load_default()
        
    draw.text((80, 12), title, fill=(166, 173, 200), font=font)
    
    # Paste raw code image
    canvas.paste(raw_img, (margin_sides, margin_top))
    
    # Output path
    out_dir = "screenshots"
    os.makedirs(out_dir, exist_ok=True)
    final_path = os.path.join(out_dir, filename)
    canvas.save(final_path, format="PNG")
    
    # Cleanup temp
    if os.path.exists(temp_path):
        os.remove(temp_path)
        
    print(f"Generated Code Screenshot: {final_path} ({canvas.width}x{canvas.height}px)")
    return final_path

def generate_all_screenshots():
    # 1. MLflow Experiment Setup Code
    mlflow_code = '''# src/models/train.py - MLflow Experiment Setup & Model Logging

import mlflow
import mlflow.pytorch

mlflow.set_experiment("Amazon_Product_Recommendation_DDM501")

with mlflow.start_run(run_name="Hybrid_SVD_NCF_Pipeline"):
    # Log Hyperparameters
    mlflow.log_params({
        "sample_limit": 300000,
        "n_components": 32,
        "embedding_dim": 32,
        "epochs": 15,
        "batch_size": 256,
        "learning_rate": 0.001
    })

    # Evaluate & Log Metrics
    mlflow.log_metric("svd_rmse", svd_rmse)
    mlflow.log_metric("svd_mae", svd_mae)
    mlflow.log_metric("ncf_rmse", ncf_rmse)
    mlflow.log_metric("ncf_mae", ncf_mae)

    # Save and Log Artifacts & PyTorch Model State
    mlflow.log_artifact("checkpoints/preprocessor.pkl")
    mlflow.log_artifact("checkpoints/svd_model.pkl")
    mlflow.pytorch.log_model(ncf_model, "ncf_pytorch_model")
'''
    render_styled_code_screenshot(mlflow_code, "screenshot_mlflow_tracking.png", title="src/models/train.py - MLflow Experiment Setup & Logging")

    # 2. Airflow DAG Definition Code
    airflow_code = '''# dags/ecommerce_recommendation_dag.py - Airflow Workflow DAG

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

dag = DAG(
    dag_id='ecommerce_product_recommendation_pipeline',
    schedule_interval='0 2 * * 0',  # Weekly run
    catchup=False,
    tags=['mlops', 'recommendation', 'mlflow', 'pytorch']
)

ingest_op = PythonOperator(task_id='ingest_and_validate', python_callable=task_ingest)
preprocess_op = PythonOperator(task_id='preprocess_data', python_callable=task_preprocess)
train_op = PythonOperator(task_id='train_and_log_mlflow', python_callable=task_train)
gate_op = PythonOperator(task_id='enforce_quality_gate', python_callable=task_quality_gate)
deploy_op = BashOperator(task_id='reload_fastapi', bash_command='curl -X POST http://localhost:8000/health')

# Task Dependency Pipeline
ingest_op >> preprocess_op >> train_op >> gate_op >> deploy_op
'''
    render_styled_code_screenshot(airflow_code, "screenshot_airflow_dag.png", title="dags/ecommerce_recommendation_dag.py - Airflow Workflow DAG")

    # 3. Pydantic Settings Configuration
    config_code = '''# src/config/settings.py - Centralized Pydantic Configuration Management

from pydantic_settings import BaseSettings
from typing import List, Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Amazon E-Commerce Recommendation System"
    VERSION: str = "1.0.0"
    
    # Dataset Paths
    REVIEWS_PATHS: List[str] = ["dataset/Cell_Phones_and_Accessories_5.json"]
    META_PATHS: List[str] = ["dataset/meta_Cell_Phones_and_Accessories.json"]
    
    # Hyperparameters
    SAMPLE_LIMIT: Optional[int] = 300_000
    SVD_COMPONENTS: int = 32
    EMBEDDING_DIM: int = 32
    EPOCHS: int = 15
    BATCH_SIZE: int = 256
    LEARNING_RATE: float = 0.001
    
    # MLflow Tracking
    MLFLOW_EXPERIMENT_NAME: str = "Amazon_Product_Recommendation_DDM501"
    MLFLOW_TRACKING_URI: str = "sqlite:///mlflow.db"

settings = Settings()
'''
    render_styled_code_screenshot(config_code, "screenshot_config_settings.png", title="src/config/settings.py - Pydantic BaseSettings Config")

    # 4. Reproducibility & Docker Configuration
    docker_code = '''# Dockerfile & Reproducibility Seed Configuration

import torch
import numpy as np
import random

def set_seed(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True

# --- Container Dockerfile ---
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
'''
    render_styled_code_screenshot(docker_code, "screenshot_reproducibility_docker.png", title="Dockerfile & Seed Setting - Reproducibility Strategy", lexer=DockerLexer())

if __name__ == "__main__":
    generate_all_screenshots()
