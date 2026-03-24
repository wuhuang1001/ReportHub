"""图片提取器

从 Word 文档中提取图片，按标题命名，记录位置信息。
"""

import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT


class ImageExtractor:
    """提取 Word 文档中的图片"""

    SUPPORTED_FORMATS = {'png', 'jpeg', 'jpg', 'gif', 'bmp'}
    UNSUPPORTED_FORMATS = {'emf', 'wmf', 'svg'}

    def __init__(self, images_dir: Path):
        """
        初始化图片提取器

        Args:
            images_dir: 图片输出目录（直接使用该目录，不再创建子目录）
        """
        self.images_dir = Path(images_dir)
        self.images_dir.mkdir(parents=True, exist_ok=True)
        self._saved_count = 0

    def extract_images(self, doc: Document, headings: List[Dict]) -> Dict:
        """
        提取图片并关联到标题

        Args:
            doc: python-docx Document 对象
            headings: 标题列表 [{'index': int, 'text': str, 'level': int}, ...]

        Returns:
            {
                'images': [{'name': 'xxx.png', 'path': 'images/xxx.png', 'heading': '标题', 'paragraph_index': int}],
                'unsupported': [{'format': 'emf', 'paragraph_index': int}],
                'paragraph_map': {paragraph_index: [image_path, ...]}
            }
        """
        result = {
            'images': [],
            'unsupported': [],
            'paragraph_map': {}
        }

        # 获取所有图片关系
        image_rels = {}
        for rel_id, rel in doc.part.rels.items():
            if rel.reltype == RT.IMAGE:
                image_rels[rel_id] = rel

        if not image_rels:
            return result

        # 构建标题索引映射
        heading_indices = {h['index']: h for h in headings}

        # 遍历段落，提取图片
        # 追踪标题层级路径，用于生成图片名称
        current_path = {}  # {level: text} 当前标题路径

        for idx, para in enumerate(doc.paragraphs):
            # 更新当前标题路径
            if idx in heading_indices:
                heading = heading_indices[idx]
                level = heading['level']
                # 清除当前级别及更深层级的路径
                current_path = {k: v for k, v in current_path.items() if k < level}
                current_path[level] = heading['text']

            # 构建图片名称前缀：{配置项名称}-{问题名称}
            # 假设 L1 是配置项名称，L2 是问题名称
            name_parts = [current_path.get(l, '') for l in sorted(current_path.keys())]
            name_prefix = '-'.join(p for p in name_parts if p)

            # 提取段落中的图片（传入 name_prefix）
            images_in_para = self._extract_images_from_paragraph(para, image_rels, name_prefix, idx)

            for img_info in images_in_para:
                if img_info['supported']:
                    result['images'].append(img_info)
                    result['paragraph_map'].setdefault(idx, []).append(img_info['path'])
                else:
                    result['unsupported'].append(img_info)

        return result

    def _extract_images_from_paragraph(self, para, image_rels: Dict, name_prefix: str, para_idx: int) -> List[Dict]:
        """
        从段落中提取图片

        Args:
            para: 段落对象
            image_rels: 图片关系映射
            name_prefix: 图片名称前缀（由标题路径组成）
            para_idx: 段落索引

        Returns:
            图片信息列表
        """
        images = []

        # 检查段落中是否有图片
        # 通过 XML 查找 drawing 元素
        drawings = para._element.xpath('.//w:drawing')
        if not drawings:
            return images

        for drawing in drawings:
            # 查找 blip 元素（图片引用）
            # 使用 findall() 方法 + Clark 表示法，兼容 lxml 6.0
            blips = drawing.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/main}blip')

            for blip in blips:
                # 获取嵌入的图片 ID
                embed_id = blip.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
                if not embed_id or embed_id not in image_rels:
                    continue

                rel = image_rels[embed_id]
                img_info = self._save_image(rel, name_prefix, para_idx)
                images.append(img_info)

        return images

    def _save_image(self, rel, name_prefix: str, para_idx: int) -> Dict:
        """
        保存单个图片

        Args:
            rel: 图片关系对象
            name_prefix: 图片名称前缀（由标题路径组成，如：配置项名称-问题名称）
            para_idx: 段落索引

        Returns:
            图片信息字典
        """
        content_type = rel.target_part.content_type
        ext = self._get_extension(content_type)
        supported = ext in self.SUPPORTED_FORMATS

        # 清理名称前缀（移除非法字符），限制长度
        safe_prefix = re.sub(r'[\\/:*?"<>|]', '-', name_prefix)[:80] if name_prefix else '未命名'

        result = {
            'paragraph_index': para_idx,
            'heading': name_prefix,
            'supported': supported,
            'format': ext
        }

        if supported:
            self._saved_count += 1
            # 图片命名：{配置项名称}-{问题名称}-图片-{编号}
            image_name = f"{safe_prefix}-图片-{self._saved_count:03d}.{ext}"
            image_path = self.images_dir / image_name

            try:
                with open(image_path, 'wb') as f:
                    f.write(rel.target_part.blob)

                result['name'] = image_name
                result['path'] = f'images/{image_name}'
                result['full_path'] = str(image_path)
            except Exception as e:
                result['supported'] = False
                result['error'] = str(e)
        else:
            result['name'] = f'{safe_prefix}.{ext}'

        return result

    def _get_extension(self, content_type: str) -> str:
        """
        从 content-type 获取扩展名

        Args:
            content_type: MIME 类型

        Returns:
            文件扩展名
        """
        type_map = {
            'image/png': 'png',
            'image/jpeg': 'jpg',
            'image/gif': 'gif',
            'image/bmp': 'bmp',
            'image/x-emf': 'emf',
            'image/x-wmf': 'wmf',
            'image/svg+xml': 'svg',
        }
        return type_map.get(content_type, 'bin')


def extract_images_from_doc(doc: Document, output_dir: Path, headings: List[Dict]) -> Dict:
    """
    便捷函数：从文档中提取图片

    Args:
        doc: Document 对象
        output_dir: 输出目录
        headings: 标题列表

    Returns:
        提取结果
    """
    extractor = ImageExtractor(output_dir)
    return extractor.extract_images(doc, headings)
