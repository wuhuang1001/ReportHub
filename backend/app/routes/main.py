"""主页路由"""

from flask import Blueprint, send_from_directory, send_file
from pathlib import Path

main_bp = Blueprint('main', __name__)

# 前端构建产物路径
DIST_PATH = Path(__file__).resolve().parent.parent.parent.parent / 'frontend' / 'dist'


@main_bp.route('/')
def index():
    """主页 - 服务前端静态文件"""
    index_file = DIST_PATH / 'index.html'
    if index_file.exists():
        return send_file(index_file)
    return {'message': 'ReportHub API is running'}, 200


@main_bp.route('/assets/<path:filename>')
def serve_assets(filename):
    """服务前端静态资源"""
    assets_path = DIST_PATH / 'assets'
    if assets_path.exists():
        return send_from_directory(assets_path, filename)
    return {'error': 'Not found'}, 404


@main_bp.route('/favicon.svg')
def serve_favicon():
    """服务 favicon"""
    favicon_path = DIST_PATH / 'favicon.svg'
    if favicon_path.exists():
        return send_file(favicon_path)
    return {'error': 'Not found'}, 404


@main_bp.route('/health')
def health():
    """健康检查"""
    return {'status': 'ok'}, 200


# Vue Router history mode fallback
@main_bp.route('/templates')
@main_bp.route('/history')
@main_bp.route('/preview')
@main_bp.route('/shared')
def spa_fallback():
    """SPA 路由回退"""
    return index()
