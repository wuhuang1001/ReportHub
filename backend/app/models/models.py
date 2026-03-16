"""数据模型定义"""

from datetime import datetime
from .. import db


class Template(db.Model):
    """模板模型"""
    __tablename__ = 'templates'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default='')
    columns = db.Column(db.JSON, default=list)  # [{"name": "问题描述", "order": 1}, ...]
    rules = db.Column(db.JSON, default=dict)    # 解析规则（预留）
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联
    records = db.relationship('ConversionRecord', backref='template', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'columns': self.columns or [],
            'rules': self.rules or {},
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class ConversionRecord(db.Model):
    """转换记录模型"""
    __tablename__ = 'conversion_records'

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('templates.id'), nullable=True)
    input_files = db.Column(db.JSON, default=list)    # 输入文件列表
    output_files = db.Column(db.JSON, default=list)   # 输出文件列表
    status = db.Column(db.String(20), default='pending')  # pending/success/failed
    error_message = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'template_id': self.template_id,
            'template_name': self.template.name if self.template else None,
            'input_files': self.input_files or [],
            'output_files': self.output_files or [],
            'status': self.status,
            'error_message': self.error_message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
