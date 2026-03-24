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
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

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
    created_at = db.Column(db.DateTime, default=datetime.now)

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


class DocumentLock(db.Model):
    """文档锁模型"""
    __tablename__ = 'document_locks'

    id = db.Column(db.Integer, primary_key=True)
    file_path = db.Column(db.String(500), nullable=False, unique=True)
    locked_by = db.Column(db.String(50))  # IP 地址
    locked_at = db.Column(db.DateTime, default=datetime.now)
    expires_at = db.Column(db.DateTime)  # 过期时间

    def is_expired(self):
        if not self.expires_at:
            return False
        return datetime.now() > self.expires_at

    def to_dict(self):
        return {
            'id': self.id,
            'file_path': self.file_path,
            'locked_by': self.locked_by,
            'locked_at': self.locked_at.isoformat() if self.locked_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None
        }


class SharedDocument(db.Model):
    """共享文档模型"""
    __tablename__ = 'shared_documents'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    original_filename = db.Column(db.String(200))  # 原始文件名
    file_path = db.Column(db.String(500), nullable=False)
    created_by = db.Column(db.String(50))  # 创建者 IP
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'original_filename': self.original_filename,
            'file_path': self.file_path,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
