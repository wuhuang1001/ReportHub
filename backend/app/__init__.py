"""Flask 应用工厂"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from pathlib import Path

db = SQLAlchemy()


def create_app():
    """创建 Flask 应用实例"""
    app = Flask(__name__)

    # 加载配置
    from .config import Config
    app.config.from_object(Config)

    # 初始化扩展
    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # 确保目录存在
    with app.app_context():
        Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)
        Path(app.config['OUTPUT_FOLDER']).mkdir(parents=True, exist_ok=True)
        Path(app.instance_path).mkdir(parents=True, exist_ok=True)

        # 导入模型（确保表定义被加载）
        from . import models

        # 初始化数据库
        db.create_all()

    # 注册蓝图
    from .routes.main import main_bp
    from .routes.template import template_bp
    from .routes.conversion import conversion_bp
    from .routes.history import history_bp
    from .routes.preview import preview_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(template_bp, url_prefix='/api')
    app.register_blueprint(conversion_bp, url_prefix='/api')
    app.register_blueprint(history_bp, url_prefix='/api')
    app.register_blueprint(preview_bp, url_prefix='/api')

    return app
