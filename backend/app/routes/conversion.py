"""文件转换 API"""

import os
import uuid
import zipfile
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file, current_app
from werkzeug.utils import secure_filename
from pathlib import Path

from .. import db
from ..models import Template, ConversionRecord
from ..services.converter import convert_word_to_excel, convert_with_mapping

conversion_bp = Blueprint('conversion', __name__)


def allowed_file(filename):
    """检查文件扩展名"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


@conversion_bp.route('/upload', methods=['POST'])
def upload_file():
    """上传文件"""
    if 'files' not in request.files:
        return jsonify({'error': '没有上传文件'}), 400

    files = request.files.getlist('files')
    if not files or all(f.filename == '' for f in files):
        return jsonify({'error': '没有选择文件'}), 400

    uploaded_files = []
    upload_folder = Path(current_app.config['UPLOAD_FOLDER'])

    for file in files:
        if file and allowed_file(file.filename):
            # 生成唯一文件名
            ext = file.filename.rsplit('.', 1)[1].lower()
            unique_name = f"{uuid.uuid4().hex}.{ext}"
            original_name = secure_filename(file.filename)

            # 保存文件
            file_path = upload_folder / unique_name
            file.save(file_path)

            uploaded_files.append({
                'original_name': original_name,
                'saved_name': unique_name,
                'path': str(file_path)
            })

    if not uploaded_files:
        return jsonify({'error': '没有有效的文件被上传'}), 400

    return jsonify({'files': uploaded_files})


@conversion_bp.route('/convert', methods=['POST'])
def convert():
    """执行转换"""
    data = request.get_json()

    if not data or not data.get('files'):
        return jsonify({'error': '没有文件需要转换'}), 400

    template_id = data.get('template_id')
    files = data['files']
    mapping_config = data.get('mappingConfig')  # 映射配置
    rules = data.get('rules')  # 识别规则
    range_start = data.get('rangeStart')  # 起始范围
    range_end = data.get('rangeEnd')  # 结束范围

    # 获取模板
    template = None
    if template_id:
        template = Template.query.get(template_id)

    # 创建转换记录
    record = ConversionRecord(
        template_id=template_id,
        input_files=[f['original_name'] for f in files],
        status='pending'
    )
    db.session.add(record)
    db.session.commit()

    try:
        # 执行转换
        output_folder = Path(current_app.config['OUTPUT_FOLDER'])
        output_files = []

        for file_info in files:
            input_path = Path(file_info['path'])
            if not input_path.exists():
                continue

            # 生成输出文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_name = f"{Path(file_info['original_name']).stem}_{timestamp}.xlsx"
            output_path = output_folder / output_name

            # 选择转换方式
            if mapping_config:
                # 获取识别规则：优先使用请求中的规则，否则从模板提取
                effective_rules = rules
                if not effective_rules and template and template.rules:
                    # template.rules 是 dict，需要提取 headingRules
                    if isinstance(template.rules, dict):
                        effective_rules = template.rules.get('headingRules')
                    else:
                        effective_rules = template.rules

                # 使用新的映射转换
                result = convert_with_mapping(
                    input_path,
                    output_path,
                    mapping_config,
                    effective_rules,
                    template.columns if template else None,
                    range_start,
                    range_end
                )
            else:
                # 使用传统转换
                convert_word_to_excel(
                    input_path,
                    output_path,
                    template.columns if template else None,
                    template.rules if template else None,
                    range_start,
                    range_end
                )
                result = {}

            output_files.append({
                'original_name': file_info['original_name'],
                'output_name': output_name,
                'path': str(output_path),
                'images': result.get('images') or [],
                'unsupported_formats': result.get('unsupported_formats') or []
            })

        # 更新记录
        record.output_files = output_files
        record.status = 'success'
        db.session.commit()

        return jsonify({
            'record_id': record.id,
            'output_files': output_files
        })

    except Exception as e:
        record.status = 'failed'
        record.error_message = str(e)
        db.session.commit()
        return jsonify({'error': str(e)}), 500


@conversion_bp.route('/download/<filename>', methods=['GET'])
def download_file(filename):
    """下载文件"""
    output_folder = Path(current_app.config['OUTPUT_FOLDER'])
    file_path = output_folder / filename

    if not file_path.exists():
        return jsonify({'error': '文件不存在'}), 404

    # 检查是否需要打包（包含图片）
    pack = request.args.get('pack', 'false').lower() == 'true'

    if pack:
        # 创建临时 ZIP 文件
        import tempfile
        zip_name = f"{Path(filename).stem}.zip"

        with tempfile.NamedTemporaryFile(suffix='.zip', delete=False) as tmp:
            tmp_path = tmp.name

        with zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            # 添加 Excel 文件
            zf.write(file_path, filename)

            # 添加图片文件夹（独立目录：images/filename_stem/）
            images_subdir = file_path.parent / 'images' / Path(filename).stem
            if images_subdir.exists():
                for img in images_subdir.iterdir():
                    if img.is_file():
                        zf.write(img, f'images/{img.name}')

        return send_file(tmp_path, as_attachment=True, download_name=zip_name)

    return send_file(file_path, as_attachment=True)
