"""文档预览 API

提供文档结构识别和预览功能。
"""

import os
import traceback
from flask import Blueprint, request, jsonify, current_app
from pathlib import Path
from docx import Document

from ..services.structure_parser import DocumentStructureParser

preview_bp = Blueprint('preview', __name__)


@preview_bp.route('/preview', methods=['POST'])
def preview_document():
    """
    预览文档结构

    接收文件路径和识别规则，返回识别结果。
    """
    try:
        data = request.get_json()
        print(f"[DEBUG] 收到预览请求: {data}")

        if not data:
            return jsonify({'success': False, 'error': '请求数据无效'}), 400

        file_path = data.get('filePath')
        if not file_path:
            return jsonify({'success': False, 'error': '缺少文件路径参数'}), 400

        # 验证文件路径
        file_path = Path(file_path)
        if not file_path.exists():
            return jsonify({'success': False, 'error': f'文件不存在: {file_path}'}), 404

        # 安全检查：确保文件在上传目录内
        upload_folder = Path(current_app.config['UPLOAD_FOLDER']).resolve()
        print(f"[DEBUG] upload_folder: {upload_folder}")
        print(f"[DEBUG] file_path resolved: {file_path.resolve()}")

        try:
            file_path = file_path.resolve()
            file_path.relative_to(upload_folder)
        except ValueError:
            return jsonify({'success': False, 'error': f'文件路径无效，不在上传目录内'}), 400

        # 检查文件扩展名
        if file_path.suffix.lower() not in ['.docx', '.doc']:
            return jsonify({'success': False, 'error': '不支持的文件格式'}), 400

        # 读取文档
        doc = Document(str(file_path))

        # 获取识别规则
        rules_data = data.get('rules') or {}
        heading_rules = rules_data.get('headingRules', None)

        # 创建解析器并解析
        parser = DocumentStructureParser(heading_rules)
        result = parser.parse(doc)

        return jsonify({
            'success': True,
            'data': {
                'hierarchyTree': result['hierarchyTree'],
                'levelStats': result['levelStats'],
                'detectedHeadings': result['headings'],
                'totalParagraphs': result['totalParagraphs']
            }
        })

    except Exception as e:
        print(f"[ERROR] 预览失败: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'解析文档失败: {str(e)}'
        }), 500


@preview_bp.route('/preview/content', methods=['POST'])
def preview_content():
    """
    获取节点详细内容
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({'success': False, 'error': '请求数据无效'}), 400

        file_path = data.get('filePath')
        start_index = data.get('startIndex', 0)
        end_index = data.get('endIndex')

        if not file_path:
            return jsonify({'success': False, 'error': '缺少文件路径参数'}), 400

        # 验证文件路径
        file_path = Path(file_path)
        if not file_path.exists():
            return jsonify({'success': False, 'error': '文件不存在'}), 404

        # 安全检查
        upload_folder = Path(current_app.config['UPLOAD_FOLDER']).resolve()
        try:
            file_path = file_path.resolve()
            file_path.relative_to(upload_folder)
        except ValueError:
            return jsonify({'success': False, 'error': '文件路径无效'}), 400

        doc = Document(str(file_path))

        # 提取指定范围的段落
        if end_index is None:
            end_index = len(doc.paragraphs)

        content_parts = []
        for idx in range(start_index, min(end_index, len(doc.paragraphs))):
            text = doc.paragraphs[idx].text.strip()
            if text:
                content_parts.append(text)

        return jsonify({
            'success': True,
            'content': '\n'.join(content_parts)
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'读取内容失败: {str(e)}'
        }), 500


@preview_bp.route('/preview/default-rules', methods=['GET'])
def get_default_rules():
    """
    获取默认识别规则
    """
    from ..services.heading_parser import DEFAULT_NUMBERING_PATTERNS

    default_rules = {
        "headingRules": [
            {
                "id": "style-rule",
                "type": "style",
                "enabled": True,
                "priority": 1,
                "config": {
                    "stylePatterns": ["Heading", "标题"],
                    "levelMapping": {
                        "Heading 1": 1, "Heading 2": 2, "Heading 3": 3,
                        "标题 1": 1, "标题 2": 2, "标题 3": 3,
                        "Heading1": 1, "Heading2": 2, "Heading3": 3
                    }
                }
            },
            {
                "id": "number-rule",
                "type": "numbering",
                "enabled": True,
                "priority": 2,
                "config": {
                    "patterns": DEFAULT_NUMBERING_PATTERNS
                }
            },
            {
                "id": "custom-rule",
                "type": "custom",
                "enabled": False,
                "priority": 5,
                "config": {
                    "patterns": []
                }
            }
        ],
        "splitLevel": 2
    }

    return jsonify({
        'success': True,
        'rules': default_rules
    })
