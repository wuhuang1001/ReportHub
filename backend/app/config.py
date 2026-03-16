"""ReportHub 配置文件"""

import os
from pathlib import Path

# 基础路径
BASE_DIR = Path(__file__).resolve().parent.parent

class Config:
    """应用配置"""

    # 密钥（生产环境应从环境变量读取）
    SECRET_KEY = os.environ.get('SECRET_KEY', 'reporthub-dev-key-change-in-production')

    # 数据库配置
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f'sqlite:///{BASE_DIR / "instance" / "reporthub.db"}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # 文件上传配置
    UPLOAD_FOLDER = BASE_DIR / 'uploads'
    OUTPUT_FOLDER = BASE_DIR / 'outputs'
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    ALLOWED_EXTENSIONS = {'docx', 'doc'}

    # CORS 配置
    CORS_ORIGINS = '*'
