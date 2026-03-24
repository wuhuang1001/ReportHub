"""Flask 应用工厂"""

import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from pathlib import Path

db = SQLAlchemy()


def get_logger():
    """获取日志器"""
    return logging.getLogger('reporthub')


def setup_logging(app):
    """配置日志"""
    log_level = logging.DEBUG if app.debug else logging.INFO

    # 配置根日志
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 降低第三方库日志级别
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)

    return logging.getLogger('reporthub')


def create_app():
    """创建 Flask 应用实例"""
    app = Flask(__name__)

    # 加载配置
    from .config import Config
    app.config.from_object(Config)

    # 配置日志
    setup_logging(app)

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
    from .routes.lock import lock_bp
    from .routes.shared import shared_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(template_bp, url_prefix='/api')
    app.register_blueprint(conversion_bp, url_prefix='/api')
    app.register_blueprint(history_bp, url_prefix='/api')
    app.register_blueprint(preview_bp, url_prefix='/api')
    app.register_blueprint(lock_bp, url_prefix='/api')
    app.register_blueprint(shared_bp, url_prefix='/api')

    return app
