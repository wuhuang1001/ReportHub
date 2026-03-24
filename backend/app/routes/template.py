"""模板管理 API"""

import json
from flask import Blueprint, request, jsonify, Response
from .. import db
from ..models import Template

template_bp = Blueprint('template', __name__)


@template_bp.route('/templates', methods=['GET'])
def list_templates():
    """获取模板列表"""
    templates = Template.query.order_by(Template.updated_at.desc()).all()
    return jsonify([t.to_dict() for t in templates])


@template_bp.route('/templates', methods=['POST'])
def create_template():
    """创建模板"""
    data = request.get_json()

    if not data or not data.get('name'):
        return jsonify({'error': '模板名称不能为空'}), 400

    template = Template(
        name=data['name'],
        description=data.get('description', ''),
        columns=data.get('columns') or [],
        rules=data.get('rules') or {}
    )

    db.session.add(template)
    db.session.commit()

    return jsonify(template.to_dict()), 201


@template_bp.route('/templates/<int:template_id>', methods=['GET'])
def get_template(template_id):
    """获取模板详情"""
    template = Template.query.get(template_id)
    if not template:
        return jsonify({'error': '模板不存在'}), 404
    return jsonify(template.to_dict())


@template_bp.route('/templates/<int:template_id>', methods=['PUT'])
def update_template(template_id):
    """更新模板"""
    template = Template.query.get(template_id)
    if not template:
        return jsonify({'error': '模板不存在'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'error': '无效的请求数据'}), 400

    if 'name' in data:
        template.name = data['name']
    if 'description' in data:
        template.description = data['description']
    if 'columns' in data:
        template.columns = data['columns']
    if 'rules' in data:
        template.rules = data['rules']

    db.session.commit()
    return jsonify(template.to_dict())


@template_bp.route('/templates/<int:template_id>', methods=['DELETE'])
def delete_template(template_id):
    """删除模板"""
    template = Template.query.get(template_id)
    if not template:
        return jsonify({'error': '模板不存在'}), 404

    db.session.delete(template)
    db.session.commit()
    return jsonify({'message': '删除成功'})


@template_bp.route('/templates/export', methods=['POST'])
def export_templates():
    """导出模板为 JSON 文件"""
    data = request.get_json()
    template_ids = data.get('ids') or []

    if not template_ids:
        return jsonify({'error': '请选择要导出的模板'}), 400

    templates = Template.query.filter(Template.id.in_(template_ids)).all()

    if not templates:
        return jsonify({'error': '未找到选中的模板'}), 404

    export_data = {
        'version': '1.0',
        'exported_at': None,  # 前端可以添加时间
        'templates': [t.to_dict() for t in templates]
    }

    # 移除 id 字段，导入时会生成新 id
    for t in export_data['templates']:
        t.pop('id', None)
        t.pop('created_at', None)
        t.pop('updated_at', None)

    json_str = json.dumps(export_data, ensure_ascii=False, indent=2)

    response = Response(
        json_str,
        mimetype='application/json',
        headers={
            'Content-Disposition': 'attachment; filename=templates.json'
        }
    )
    return response


@template_bp.route('/templates/import', methods=['POST'])
def import_templates():
    """从 JSON 文件导入模板"""
    if 'file' not in request.files:
        return jsonify({'error': '未上传文件'}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({'error': '未选择文件'}), 400

    try:
        content = file.read().decode('utf-8')
        data = json.loads(content)
    except json.JSONDecodeError:
        return jsonify({'error': '无效的 JSON 文件'}), 400
    except Exception as e:
        return jsonify({'error': f'读取文件失败: {str(e)}'}), 400

    templates_data = data.get('templates') or []
    if not templates_data:
        return jsonify({'error': '文件中没有模板数据'}), 400

    imported = []
    for t in templates_data:
        if not t.get('name'):
            continue

        template = Template(
            name=t['name'],
            description=t.get('description') or '',
            columns=t.get('columns') or [],
            rules=t.get('rules') or {}
        )
        db.session.add(template)
        imported.append(t['name'])

    db.session.commit()

    return jsonify({
        'message': f'成功导入 {len(imported)} 个模板',
        'imported': imported
    })
