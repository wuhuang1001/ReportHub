"""核心转换引擎"""

from pathlib import Path
from docx import Document
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from typing import List, Dict, Any, Optional, Tuple

from .structure_parser import DocumentStructureParser
from .image_extractor import ImageExtractor


def convert_word_to_excel(input_path, output_path, columns=None, rules=None,
                          range_start=None, range_end=None):
    """
    将 Word 文档转换为 Excel 文件

    Args:
        input_path: Word 文件路径
        output_path: Excel 输出路径
        columns: 列定义 [{"name": "问题描述", "order": 1}, ...]
        rules: 解析规则（预留）
        range_start: 起始段落索引（包含）
        range_end: 结束段落索引（不包含）
    """
    # 读取 Word 文档
    doc = Document(input_path)

    # 创建 Excel 工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = "问题单"

    # 设置默认列
    if not columns:
        columns = [
            {"name": "序号", "order": 1},
            {"name": "问题描述", "order": 2},
            {"name": "发现时间", "order": 3},
            {"name": "状态", "order": 4}
        ]

    # 按顺序排序列
    columns = sorted(columns, key=lambda x: x.get('order', 0))

    # 写入表头
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    for col_idx, col_def in enumerate(columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_def['name'])
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border

    # 解析 Word 内容
    paragraphs_data = extract_paragraphs(doc, rules, range_start, range_end)

    # 写入数据
    for row_idx, para_data in enumerate(paragraphs_data, 2):
        for col_idx, col_def in enumerate(columns, 1):
            col_name = col_def['name']
            value = para_data.get(col_name, '')

            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border
            cell.alignment = Alignment(vertical='center', wrap_text=True)

        # 序号自动填充
        ws.cell(row=row_idx, column=1, value=row_idx - 1)

    # 自动调整列宽
    for col_idx, col_def in enumerate(columns, 1):
        col_letter = ws.cell(row=1, column=col_idx).column_letter
        ws.column_dimensions[col_letter].width = max(15, len(col_def['name']) * 2)

    # 保存文件
    wb.save(output_path)


def extract_paragraphs(doc, rules=None, range_start=None, range_end=None):
    """
    从 Word 文档中提取段落数据

    Args:
        doc: Document 对象
        rules: 解析规则（预留扩展）
        range_start: 起始段落索引（包含）
        range_end: 结束段落索引（不包含）

    Returns:
        list: 段落数据列表 [{"问题描述": "...", ...}, ...]
    """
    paragraphs_data = []

    current_section = ""
    current_content = []

    # 确定范围
    start_idx = range_start if range_start is not None else 0
    end_idx = range_end if range_end is not None else len(doc.paragraphs)

    for idx, para in enumerate(doc.paragraphs):
        # 范围过滤
        if idx < start_idx or idx >= end_idx:
            continue

        text = para.text.strip()
        if not text:
            continue

        # 判断是否为标题（根据样式或格式）
        is_heading = (
            para.style.name.startswith('Heading') or
            para.style.name.startswith('标题') or
            (para.runs and para.runs[0].bold and len(text) < 50)
        )

        if is_heading:
            # 保存上一个章节的内容
            if current_content:
                paragraphs_data.append({
                    "问题描述": "\n".join(current_content),
                    "发现时间": "",
                    "状态": "待处理"
                })
                current_content = []

            current_section = text
        else:
            current_content.append(text)

    # 保存最后一个章节的内容
    if current_content:
        paragraphs_data.append({
            "问题描述": "\n".join(current_content),
            "发现时间": "",
            "状态": "待处理"
        })

    # 如果没有提取到内容，尝试简单段落提取
    if not paragraphs_data:
        for idx, para in enumerate(doc.paragraphs):
            # 范围过滤
            if idx < start_idx or idx >= end_idx:
                continue

            text = para.text.strip()
            if text:
                paragraphs_data.append({
                    "问题描述": text,
                    "发现时间": "",
                    "状态": "待处理"
                })

    return paragraphs_data


def convert_with_mapping(input_path: str, output_path: str, mapping_config: Dict,
                          rules: Optional[List[Dict]] = None, columns: Optional[List[Dict]] = None,
                          range_start: Optional[int] = None, range_end: Optional[int] = None):
    """
    使用映射配置将 Word 文档转换为 Excel 文件

    Args:
        input_path: Word 文件路径
        output_path: Excel 输出路径
        mapping_config: 映射配置
            {
                "splitLevel": 4,
                "fieldExtraction": {"enabled": true, "splitByField": "问题位置"},
                "fieldMappings": [
                    {"sourceField": "问题位置", "targetColumn": "软件问题位置"},
                    {"sourceField": "问题描述", "targetColumn": "问题描述"}
                ]
            }
        rules: 标题识别规则
        columns: 模板列定义
        range_start: 起始段落索引（包含）
        range_end: 结束段落索引（不包含）
    """
    # 读取 Word 文档
    doc = Document(input_path)

    # 解析文档结构
    parser = DocumentStructureParser(rules)
    structure = parser.parse(doc)

    # 获取扁平化结构
    split_level = mapping_config.get('splitLevel', 2)
    flattened = parser.get_flattened_structure(doc, rules, split_level)

    if not flattened:
        return convert_word_to_excel(input_path, output_path, columns, rules, range_start, range_end)

    # 范围过滤
    if range_start is not None or range_end is not None:
        flattened = [
            item for item in flattened
            if (range_start is None or item['index'] >= range_start) and
               (range_end is None or item['index'] < range_end)
        ]

    if not flattened:
        # 范围内无内容，创建空 Excel
        columns = columns or [{"name": "序号", "order": 1}]
        _write_excel(output_path, columns, [])
        return {'output_path': output_path, 'images': [], 'unsupported_formats': []}

    # 问题筛选
    problem_filter = mapping_config.get('problemFilter') or {}
    if problem_filter.get('enabled'):
        pattern = problem_filter.get('pattern', '-问题')
        mode = problem_filter.get('mode', 'include')

        if mode == 'include':
            # 只保留标题包含关键词的项
            flattened = [f for f in flattened if pattern in f['text']]
        else:
            # 排除标题包含关键词的项
            flattened = [f for f in flattened if pattern not in f['text']]

    if not flattened:
        # 筛选后无内容，创建空 Excel
        columns = columns or [{"name": "序号", "order": 1}]
        _write_excel(output_path, columns, [])
        return {'output_path': output_path, 'images': [], 'unsupported_formats': []}

    # 提取图片 - 为每次转换创建独立目录
    output_dir = Path(output_path).parent
    images_subdir = output_dir / 'images' / Path(output_path).stem  # 独立图片目录
    extractor = ImageExtractor(images_subdir)
    image_result = extractor.extract_images(doc, structure['headings'])

    # 提取数据行（包含字段提取）
    rows_data = _extract_rows_with_mapping(flattened, mapping_config, doc, image_result['paragraph_map'])

    # 构建列定义：合并模板列 + 映射列
    columns = _build_columns_with_template(mapping_config, rows_data, columns, image_result['images'])

    # 创建 Excel
    _write_excel(output_path, columns, rows_data)

    return {
        'output_path': output_path,
        'images': image_result['images'],
        'unsupported_formats': image_result['unsupported']
    }


def _build_columns_with_template(mapping_config: Dict, rows_data: List[Dict],
                                   template_columns: Optional[List[Dict]] = None,
                                   images: List[Dict] = None) -> List[Dict]:
    """
    合并模板列和映射列

    规则：
    - 默认列：序号、配置项名称、漏洞名称
    - 模板有、映射有 → 保留，填入值
    - 模板有、映射无 → 保留，值置空
    - 模板无、映射有 → 新增列
    - 未映射的字段 → 不输出（只有映射表中的字段才会输出）
    - 有图片时自动添加"图片路径"列
    """
    columns = []
    seen_names = set()
    order = 1

    # 添加序号列
    columns.append({"name": "序号", "order": order})
    seen_names.add("序号")
    order += 1

    # 默认列：配置项名称、漏洞名称
    columns.append({"name": "配置项名称", "order": order})
    seen_names.add("配置项名称")
    order += 1
    columns.append({"name": "漏洞名称", "order": order})
    seen_names.add("漏洞名称")
    order += 1

    # 先添加模板列
    if template_columns:
        for col in template_columns:
            col_name = col.get('name') or ''
            if col_name and col_name not in seen_names:
                columns.append({"name": col_name, "order": order})
                seen_names.add(col_name)
                order += 1

    # 构建映射：sourceField -> targetColumn
    field_mappings = mapping_config.get('fieldMappings') or []
    source_to_target = {}
    for fm in field_mappings:
        source = fm.get('sourceField') or ''
        target = fm.get('targetColumn') or ''
        if source and target:
            source_to_target[source] = target

    # 添加映射目标列（模板中没有的）
    for target_col in source_to_target.values():
        if target_col not in seen_names:
            columns.append({"name": target_col, "order": order})
            seen_names.add(target_col)
            order += 1

    # 如果有图片，添加"图片路径"列
    if images:
        columns.append({"name": "图片路径", "order": order})
        seen_names.add("图片路径")

    return columns


def _extract_rows_with_mapping(flattened: List[Dict], mapping_config: Dict, doc: Document,
                                paragraph_map: Dict = None) -> List[Dict]:
    """根据映射配置提取数据行"""
    import re

    rows = []
    paragraph_map = paragraph_map or {}

    field_mappings = mapping_config.get('fieldMappings') or []
    field_extraction = mapping_config.get('fieldExtraction') or {}
    title_level_config = mapping_config.get('titleLevelConfig') or {}

    # 构建字段映射：sourceField -> targetColumn
    source_to_target = {}
    for fm in field_mappings:
        source = fm.get('sourceField') or ''
        target = fm.get('targetColumn') or ''
        if source and target:
            source_to_target[source] = target

    # 字段提取配置
    extraction_enabled = field_extraction.get('enabled', False)
    split_by_field = field_extraction.get('splitByField') or '问题位置'

    for item in flattened:
        level = item['level']
        text = item['text']
        content = item.get('content') or ''
        parent_path = item.get('parentPath') or {}
        index = item.get('index')

        # 构建完整的标题路径（包含当前标题）
        full_path = {**parent_path, level: text}

        # 根据内容范围收集图片路径
        content_start = item.get('contentStartIndex', index)
        content_end = item.get('contentEndIndex', content_start + 1)

        image_paths = []
        for idx in range(content_start, content_end):
            if idx in paragraph_map:
                image_paths.extend(paragraph_map[idx])

        # 如果启用了分割，按分割字段切分内容
        if extraction_enabled and content:
            content_blocks = _split_content_by_field(content, split_by_field)

            for block in content_blocks:
                row = _build_row_v2(
                    full_path, block,
                    extraction_enabled,
                    source_to_target,
                    title_level_config
                )
                # 添加图片路径
                if image_paths:
                    row['图片路径'] = '; '.join(image_paths)
                rows.append(row)
        else:
            row = _build_row_v2(
                full_path, content,
                False,
                source_to_target,
                title_level_config
            )
            # 添加图片路径
            if image_paths:
                row['图片路径'] = '; '.join(image_paths)
            rows.append(row)

    return rows


def _extract_fields_chinese(content: str) -> Dict[str, str]:
    """
    从内容中提取中文字段名和值

    规则：
    1. 字段名必须以中文字符开头，后跟冒号
    2. 值可以跨多行，直到下一个中文字段名

    Args:
        content: 文本内容

    Returns:
        {字段名: 值} 字典
    """
    import re

    # 匹配中文字符开头的字段名（行首，后跟冒号）
    pattern = r'(?m)^([\u4e00-\u9fa5][^\n:：]*?)[：:]'

    matches = list(re.finditer(pattern, content))
    fields = {}

    for i, m in enumerate(matches):
        key = m.group(1).strip()
        # 值的起始位置是冒号后
        value_start = m.end()
        # 值的结束位置是下一个字段名的起始位置，或文本结束
        if i + 1 < len(matches):
            value_end = matches[i + 1].start()
        else:
            value_end = len(content)

        value = content[value_start:value_end].strip()
        fields[key] = value

    return fields


def _build_row_v2(full_path: Dict, content: str,
                   extraction_enabled: bool,
                   source_to_target: Dict,
                   title_level_config: Dict = None) -> Dict:
    """构建单行数据

    Args:
        full_path: 标题路径 {level: text}
        content: 内容文本
        extraction_enabled: 是否启用分割（已废弃，字段提取始终进行）
        source_to_target: 字段映射 {sourceField: targetColumn}
        title_level_config: 标题级别配置 {configItemLevel: int, vulnerabilityLevel: int}
    """
    row = {}

    # 1. 提取原始字段
    raw_fields = {}

    # 添加标题路径字段
    for lvl, txt in full_path.items():
        raw_fields[f'L{lvl}'] = txt

    # 字段提取：始终进行（和后端预览一致）
    if content:
        raw_fields.update(_extract_fields_chinese(content))

    # 2. 根据配置提取配置项名称和漏洞名称
    title_level_config = title_level_config or {}
    config_item_level = title_level_config.get('configItemLevel')
    vuln_level = title_level_config.get('vulnerabilityLevel')

    if config_item_level and config_item_level in full_path:
        row['配置项名称'] = full_path[config_item_level]
    if vuln_level and vuln_level in full_path:
        row['漏洞名称'] = full_path[vuln_level]

    # 3. 输出映射表中配置的字段
    for source, target in source_to_target.items():
        if source in raw_fields:
            row[target] = raw_fields[source]

    return row


def _split_content_by_field(content: str, split_field: str) -> List[str]:
    """按指定字段分割内容为多个块"""
    import re

    if not split_field:
        return [content]

    # 匹配分割字段开头的位置（支持中英文冒号）
    # 例如：问题位置： 或 问题位置:
    pattern = rf'(^|\n)({re.escape(split_field)})[：:]'

    # 找到所有分割点
    matches = list(re.finditer(pattern, content))

    if not matches:
        return [content]

    blocks = []
    for i, match in enumerate(matches):
        start = match.end() - len(match.group(2)) - 1  # 包含字段名
        if i + 1 < len(matches):
            end = matches[i + 1].start()
        else:
            end = len(content)

        block = content[start:end].strip()
        if block:
            blocks.append(block)

    return blocks if blocks else [content]


def _write_excel(output_path: str, columns: List[Dict], rows_data: List[Dict]):
    """写入 Excel 文件"""
    wb = Workbook()
    ws = wb.active
    ws.title = "问题单"

    # 样式定义
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # 写入表头
    for col_idx, col_def in enumerate(columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_def['name'])
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border

    # 写入数据
    for row_idx, row_data in enumerate(rows_data, 2):
        for col_idx, col_def in enumerate(columns, 1):
            col_name = col_def['name']

            # 序号列自动填充
            if col_name == '序号':
                value = row_idx - 1
            else:
                value = row_data.get(col_name, '')

            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border
            cell.alignment = Alignment(vertical='center', wrap_text=True)

    # 自动调整列宽
    for col_idx, col_def in enumerate(columns, 1):
        col_letter = ws.cell(row=1, column=col_idx).column_letter
        ws.column_dimensions[col_letter].width = max(15, len(col_def['name']) * 2)

    # 保存文件
    wb.save(output_path)
