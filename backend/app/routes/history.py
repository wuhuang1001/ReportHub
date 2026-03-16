"""历史记录 API"""

from flask import Blueprint, jsonify
from ..models import ConversionRecord

history_bp = Blueprint('history', __name__)


@history_bp.route('/history', methods=['GET'])
def list_history():
    """获取历史记录列表"""
    records = ConversionRecord.query.order_by(ConversionRecord.created_at.desc()).all()
    return jsonify([r.to_dict() for r in records])


@history_bp.route('/history/<int:record_id>', methods=['GET'])
def get_history(record_id):
    """获取历史记录详情"""
    record = ConversionRecord.query.get(record_id)
    if not record:
        return jsonify({'error': '记录不存在'}), 404
    return jsonify(record.to_dict())
