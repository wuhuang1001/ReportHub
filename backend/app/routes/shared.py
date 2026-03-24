"""共享文档 API

提供共享文档的管理和协作编辑功能。
"""

import os
import shutil
from flask import Blueprint, request, jsonify, current_app, send_file
from pathlib import Path
from datetime import datetime, timedelta
from openpyxl import load_workbook

from .. import db
from ..models import SharedDocument, DocumentLock
from ..services.excel_reader import ExcelReader, ExcelWriter

shared_bp = Blueprint('shared', __name__)

# 共享文档存储目录
SHARED_FOLDER = 'shared'

# 锁超时时间
LOCK_TIMEOUT = timedelta(minutes=30)


@shared_bp.route('/shared', methods=['GET'])
def list_shared():
    """获取共享文档列表"""
    documents = SharedDocument.query.order_by(SharedDocument.updated_at.desc()).all()

    result = []
    for doc in documents:
        doc_dict = doc.to_dict()
        # 查询锁定状态
        lock = DocumentLock.query.filter_by(file_path=doc.file_path).first()
        if lock and not lock.is_expired():
            doc_dict['locked'] = True
            doc_dict['locked_by'] = lock.locked_by
        else:
            doc_dict['locked'] = False
        result.append(doc_dict)

    return jsonify(result)


@shared_bp.route('/shared', methods=['POST'])
def create_shared():
    """创建新的共享文档（直接上传）"""
    # 这个可以后续扩展支持直接上传 Excel
    return jsonify({'error': '请使用 /shared/import 接口'}), 400


@shared_bp.route('/shared/import', methods=['POST'])
def import_from_history():
    """从历史记录导入到共享文档"""
    data = request.get_json()
    filename = data.get('filename')
    display_name = data.get('name', filename)

    if not filename:
        return jsonify({'error': '缺少文件名参数'}), 400

    # 源文件路径
    output_folder = Path(current_app.config['OUTPUT_FOLDER'])
    source_path = output_folder / filename

    if not source_path.exists():
        return jsonify({'error': '文件不存在'}), 404

    # 创建共享目录
    shared_folder = output_folder / SHARED_FOLDER
    shared_folder.mkdir(exist_ok=True)

    # 生成唯一文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    shared_filename = f"{Path(filename).stem}_{timestamp}.xlsx"
    shared_path = shared_folder / shared_filename

    # 复制文件
    shutil.copy2(source_path, shared_path)

    # 创建数据库记录
    doc = SharedDocument(
        name=display_name,
        original_filename=filename,
        file_path=str(shared_path),
        created_by=request.remote_addr
    )
    db.session.add(doc)
    db.session.commit()

    return jsonify({
        'success': True,
        'document': doc.to_dict()
    })


@shared_bp.route('/shared/<int:doc_id>', methods=['GET'])
def get_shared_document(doc_id):
    """获取共享文档内容"""
    doc = SharedDocument.query.get(doc_id)
    if not doc:
        return jsonify({'error': '文档不存在'}), 404

    # 尝试获取锁
    client_ip = request.remote_addr
    lock = DocumentLock.query.filter_by(file_path=doc.file_path).first()

    if lock and not lock.is_expired() and lock.locked_by != client_ip:
        # 被其他用户锁定
        return jsonify({
            'success': False,
            'locked': True,
            'locked_by': lock.locked_by,
            'message': f'文档正在被 {lock.locked_by} 编辑'
        }), 423  # Locked

    # 读取 Excel
    try:
        reader = ExcelReader(doc.file_path)
        content = reader.read()

        # 为当前用户获取锁
        if not lock or lock.is_expired():
            if lock:
                db.session.delete(lock)
            new_lock = DocumentLock(
                file_path=doc.file_path,
                locked_by=client_ip,
                expires_at=datetime.now() + LOCK_TIMEOUT
            )
            db.session.add(new_lock)
            db.session.commit()

        return jsonify({
            'success': True,
            'document': doc.to_dict(),
            'content': content,
            'has_lock': True
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@shared_bp.route('/shared/<int:doc_id>', methods=['PUT'])
def save_shared_document(doc_id):
    """保存共享文档修改"""
    doc = SharedDocument.query.get(doc_id)
    if not doc:
        return jsonify({'error': '文档不存在'}), 404

    # 验证锁
    client_ip = request.remote_addr
    lock = DocumentLock.query.filter_by(file_path=doc.file_path).first()

    if not lock or lock.locked_by != client_ip:
        return jsonify({'error': '无权修改，文档未被锁定或被其他用户锁定'}), 403

    data = request.get_json()
    rows = data.get('rows') or []

    try:
        # 写入 Excel
        writer = ExcelWriter(doc.file_path)
        writer.write(rows)

        # 更新时间
        doc.updated_at = datetime.now()

        # 释放锁（可选，让用户手动释放）
        if data.get('release_lock', False):
            db.session.delete(lock)

        db.session.commit()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@shared_bp.route('/shared/<int:doc_id>/release', methods=['POST'])
def release_document_lock(doc_id):
    """释放文档锁"""
    doc = SharedDocument.query.get(doc_id)
    if not doc:
        return jsonify({'error': '文档不存在'}), 404

    client_ip = request.remote_addr
    lock = DocumentLock.query.filter_by(file_path=doc.file_path).first()

    if lock and lock.locked_by == client_ip:
        db.session.delete(lock)
        db.session.commit()

    return jsonify({'success': True})


@shared_bp.route('/shared/<int:doc_id>', methods=['DELETE'])
def delete_shared_document(doc_id):
    """删除共享文档"""
    doc = SharedDocument.query.get(doc_id)
    if not doc:
        return jsonify({'error': '文档不存在'}), 404

    # 检查锁
    lock = DocumentLock.query.filter_by(file_path=doc.file_path).first()
    if lock and not lock.is_expired():
        return jsonify({'error': '文档正在被编辑，无法删除'}), 423

    # 删除文件
    try:
        Path(doc.file_path).unlink()
    except:
        pass

    # 删除数据库记录
    db.session.delete(doc)
    db.session.commit()

    return jsonify({'success': True})


@shared_bp.route('/shared/<int:doc_id>/add-row', methods=['POST'])
def add_row(doc_id):
    """添加一行数据"""
    doc = SharedDocument.query.get(doc_id)
    if not doc:
        return jsonify({'error': '文档不存在'}), 404

    # 验证锁
    client_ip = request.remote_addr
    lock = DocumentLock.query.filter_by(file_path=doc.file_path).first()

    if not lock or lock.locked_by != client_ip:
        return jsonify({'error': '无权修改'}), 403

    data = request.get_json()
    row_data = data.get('row') or {}

    try:
        writer = ExcelWriter(doc.file_path)
        writer.add_row(row_data)

        doc.updated_at = datetime.now()
        db.session.commit()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@shared_bp.route('/shared/<int:doc_id>/delete-row', methods=['POST'])
def delete_row(doc_id):
    """删除一行数据"""
    doc = SharedDocument.query.get(doc_id)
    if not doc:
        return jsonify({'error': '文档不存在'}), 404

    # 验证锁
    client_ip = request.remote_addr
    lock = DocumentLock.query.filter_by(file_path=doc.file_path).first()

    if not lock or lock.locked_by != client_ip:
        return jsonify({'error': '无权修改'}), 403

    data = request.get_json()
    row_index = data.get('rowIndex')

    if row_index is None:
        return jsonify({'error': '缺少行号'}), 400

    try:
        writer = ExcelWriter(doc.file_path)
        writer.delete_row(row_index)

        doc.updated_at = datetime.now()
        db.session.commit()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@shared_bp.route('/shared/<int:doc_id>/export', methods=['GET'])
def export_shared_document(doc_id):
    """导出共享文档为 Excel 文件下载"""
    doc = SharedDocument.query.get(doc_id)
    if not doc:
        return jsonify({'error': '文档不存在'}), 404

    file_path = Path(doc.file_path)
    if not file_path.exists():
        return jsonify({'error': '文件不存在'}), 404

    # 使用原始文件名或显示名称
    export_name = doc.original_filename or f"{doc.name}.xlsx"

    return send_file(
        file_path,
        as_attachment=True,
        download_name=export_name
    )
