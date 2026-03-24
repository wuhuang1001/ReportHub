"""文档锁 API

提供文档锁定功能，防止多人同时编辑同一文档。
"""

from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
from .. import db
from ..models import DocumentLock

lock_bp = Blueprint('lock', __name__)

# 锁超时时间：30分钟
LOCK_TIMEOUT = timedelta(minutes=30)


@lock_bp.route('/lock', methods=['POST'])
def acquire_lock():
    """
    获取文档锁

    请求体: {"filePath": "/path/to/file"}
    返回: {"success": true} 或 {"success": false, "locked": true, "locked_by": "IP"}
    """
    data = request.get_json()
    if not data or not data.get('filePath'):
        return jsonify({'error': '缺少 filePath 参数'}), 400

    file_path = data['filePath']
    client_ip = request.remote_addr

    # 检查是否存在有效锁
    existing = DocumentLock.query.filter_by(file_path=file_path).first()

    if existing and not existing.is_expired():
        return jsonify({
            'success': False,
            'locked': True,
            'locked_by': existing.locked_by,
            'locked_at': existing.locked_at.isoformat() if existing.locked_at else None
        })

    # 删除过期锁
    if existing:
        db.session.delete(existing)

    # 创建新锁
    lock = DocumentLock(
        file_path=file_path,
        locked_by=client_ip,
        expires_at=datetime.now() + LOCK_TIMEOUT
    )
    db.session.add(lock)
    db.session.commit()

    return jsonify({
        'success': True,
        'locked': False,
        'locked_by': client_ip
    })


@lock_bp.route('/unlock', methods=['POST'])
def release_lock():
    """
    释放文档锁

    请求体: {"filePath": "/path/to/file"}
    返回: {"success": true}
    """
    data = request.get_json()
    if not data or not data.get('filePath'):
        return jsonify({'error': '缺少 filePath 参数'}), 400

    file_path = data['filePath']
    client_ip = request.remote_addr

    lock = DocumentLock.query.filter_by(file_path=file_path).first()

    # 只有锁的持有者才能释放锁
    if lock and lock.locked_by == client_ip:
        db.session.delete(lock)
        db.session.commit()

    return jsonify({'success': True})


@lock_bp.route('/lock/status', methods=['GET'])
def lock_status():
    """
    查询锁状态

    参数: ?filePath=/path/to/file
    返回: {"locked": true/false, "locked_by": "IP", "locked_at": "..."}
    """
    file_path = request.args.get('filePath')
    if not file_path:
        return jsonify({'error': '缺少 filePath 参数'}), 400

    lock = DocumentLock.query.filter_by(file_path=file_path).first()

    if lock and not lock.is_expired():
        return jsonify({
            'locked': True,
            'locked_by': lock.locked_by,
            'locked_at': lock.locked_at.isoformat() if lock.locked_at else None
        })

    return jsonify({'locked': False})


@lock_bp.route('/lock/cleanup', methods=['POST'])
def cleanup_expired_locks():
    """
    清理过期锁（可由定时任务调用）
    """
    expired_count = DocumentLock.query.filter(
        DocumentLock.expires_at < datetime.now()
    ).delete()
    db.session.commit()

    return jsonify({
        'success': True,
        'cleaned': expired_count
    })
