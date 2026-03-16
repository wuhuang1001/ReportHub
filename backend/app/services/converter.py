"""核心转换引擎"""

from pathlib import Path
from docx import Document
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from typing import List, Dict, Any, Optional

from .structure_parser import DocumentStructureParser


def convert_word_to_excel(input_path, output_path, columns=None, rules=None):
    """
    将 Word 文档转换为 Excel 文件

    Args:
        input_path: Word 文件路径
        output_path: Excel 输出路径
        columns: 列定义 [{"name": "问题描述", "order": 1}, ...]
        rules: 解析规则（预留）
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
    paragraphs_data = extract_paragraphs(doc, rules)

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


def extract_paragraphs(doc, rules=None):
    """
    从 Word 文档中提取段落数据

    Args:
        doc: Document 对象
        rules: 解析规则（预留扩展）

    Returns:
        list: 段落数据列表 [{"问题描述": "...", ...}, ...]
    """
    paragraphs_data = []

    current_section = ""
    current_content = []

    for para in doc.paragraphs:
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
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs_data.append({
                    "问题描述": text,
                    "发现时间": "",
                    "状态": "待处理"
                })

    return paragraphs_data


def convert_with_mapping(input_path: str, output_path: str, mapping_config: Dict,
                          rules: Optional[List[Dict]] = None, columns: Optional[List[Dict]] = None):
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
        return convert_word_to_excel(input_path, output_path, columns, rules)

    # 提取数据行（包含字段提取）
    rows_data = _extract_rows_with_mapping(flattened, mapping_config, doc)

    # 构建列定义：合并模板列 + 映射列
    columns = _build_columns_with_template(mapping_config, rows_data, columns)

    # 创建 Excel
    _write_excel(output_path, columns, rows_data)


def _build_columns_from_data(mapping_config: Dict, rows_data: List[Dict]) -> List[Dict]:
    """根据提取的数据行构建列定义"""
    columns = []
    seen_names = set()
    order = 1

    # 添加序号列
    columns.append({"name": "序号", "order": order})
    seen_names.add("序号")
    order += 1

    # 从字段映射添加列
    field_mappings = mapping_config.get('fieldMappings', [])
    for fm in field_mappings:
        col_name = fm.get('targetColumn', '')
        if col_name and col_name not in seen_names:
            columns.append({"name": col_name, "order": order})
            seen_names.add(col_name)
            order += 1

    # 从内容映射添加列
    content_mapping = mapping_config.get('contentMapping', {})
    content_col = content_mapping.get('targetColumn', '')
    if content_col and content_col not in seen_names:
        columns.append({"name": content_col, "order": order})
        seen_names.add(content_col)
        order += 1

    # 从数据行中发现所有字段名（字段提取产生的列）
    for row in rows_data:
        for key in row.keys():
            if key not in seen_names:
                columns.append({"name": key, "order": order})
                seen_names.add(key)
                order += 1

    # 从问题标记添加列
    problem_marker = mapping_config.get('problemMarker', {})
    if problem_marker.get('enabled'):
        marker_col = problem_marker.get('targetColumn', '状态')
        if marker_col not in seen_names:
            columns.append({"name": marker_col, "order": order})
            seen_names.add(marker_col)
            order += 1

    return columns


def _build_columns_with_template(mapping_config: Dict, rows_data: List[Dict],
                                   template_columns: Optional[List[Dict]] = None) -> List[Dict]:
    """
    合并模板列和映射列

    规则：
    - 模板有、映射有 → 保留，填入值
    - 模板有、映射无 → 保留，值置空
    - 模板无、映射有 → 新增列
    - 未映射的字段 → 不输出（只有映射表中的字段才会输出）
    """
    columns = []
    seen_names = set()
    order = 1

    # 添加序号列
    columns.append({"name": "序号", "order": order})
    seen_names.add("序号")
    order += 1

    # 先添加模板列
    if template_columns:
        for col in template_columns:
            col_name = col.get('name', '')
            if col_name and col_name not in seen_names:
                columns.append({"name": col_name, "order": order})
                seen_names.add(col_name)
                order += 1

    # 构建映射：sourceField -> targetColumn
    field_mappings = mapping_config.get('fieldMappings', [])
    source_to_target = {}
    for fm in field_mappings:
        source = fm.get('sourceField', '')
        target = fm.get('targetColumn', '')
        if source and target:
            source_to_target[source] = target

    # 添加映射目标列（模板中没有的）
    for target_col in source_to_target.values():
        if target_col not in seen_names:
            columns.append({"name": target_col, "order": order})
            seen_names.add(target_col)
            order += 1

    # 注意：不再自动添加未映射的字段

    return columns


def _build_columns_from_mapping(mapping_config: Dict, flattened: List[Dict]) -> List[Dict]:
    """根据映射配置构建列定义"""
    import re

    columns = []
    seen_names = set()
    order = 1

    # 添加序号列
    columns.append({"name": "序号", "order": order})
    seen_names.add("序号")
    order += 1

    # 从字段映射添加列
    field_mappings = mapping_config.get('fieldMappings', [])
    for fm in field_mappings:
        col_name = fm.get('targetColumn', '')
        if col_name and col_name not in seen_names:
            columns.append({"name": col_name, "order": order})
            seen_names.add(col_name)
            order += 1

    # 从内容映射添加列
    content_mapping = mapping_config.get('contentMapping', {})
    content_col = content_mapping.get('targetColumn', '')
    if content_col and content_col not in seen_names:
        columns.append({"name": content_col, "order": order})
        seen_names.add(content_col)
        order += 1

    # 字段提取：扫描内容发现所有可能的字段名
    field_extraction = mapping_config.get('fieldExtraction', {})
    if field_extraction.get('enabled', False):
        # 从已有数据中提取字段名
        extraction_patterns = field_extraction.get('patterns', [])
        default_kv_pattern = r'^([^\n:：]+)[：:]\s*(.+?)(?=(?:\n[^\n:：]+[：:])|$)'
        patterns = extraction_patterns if extraction_patterns else [default_kv_pattern]

        for item in flattened:
            content = item.get('content', '')
            if content:
                for pattern in patterns:
                    try:
                        matches = re.findall(pattern, content, re.MULTILINE | re.DOTALL)
                        for match in matches:
                            if len(match) >= 2:
                                key = match[0].strip()
                                if key and key not in seen_names:
                                    columns.append({"name": key, "order": order})
                                    seen_names.add(key)
                                    order += 1
                    except re.error:
                        continue

    # 从问题标记添加列
    problem_marker = mapping_config.get('problemMarker', {})
    if problem_marker.get('enabled'):
        marker_col = problem_marker.get('targetColumn', '状态')
        if marker_col not in seen_names:
            columns.append({"name": marker_col, "order": order})
            seen_names.add(marker_col)
            order += 1

    return columns


def _extract_rows_with_mapping(flattened: List[Dict], mapping_config: Dict, doc: Document) -> List[Dict]:
    """根据映射配置提取数据行"""
    import re

    rows = []

    field_mappings = mapping_config.get('fieldMappings', [])
    field_extraction = mapping_config.get('fieldExtraction', {})

    # 构建字段映射：sourceField -> targetColumn
    source_to_target = {}
    for fm in field_mappings:
        source = fm.get('sourceField', '')
        target = fm.get('targetColumn', '')
        if source and target:
            source_to_target[source] = target

    # 字段提取配置
    extraction_enabled = field_extraction.get('enabled', False)
    split_by_field = field_extraction.get('splitByField', '问题位置')

    # 默认的键值对模式
    default_kv_pattern = r'^([^\n:：]+)[：:]\s*(.+?)(?=(?:\n[^\n:：]+[：:])|$)'

    for item in flattened:
        level = item['level']
        text = item['text']
        content = item.get('content', '')
        parent_path = item.get('parentPath', {})

        # 构建完整的标题路径（包含当前标题）
        full_path = {**parent_path, level: text}

        # 如果启用了字段提取，按分割字段切分内容
        if extraction_enabled and content:
            content_blocks = _split_content_by_field(content, split_by_field)

            for block in content_blocks:
                row = _build_row_v2(
                    full_path, block,
                    extraction_enabled, default_kv_pattern,
                    source_to_target
                )
                rows.append(row)
        else:
            row = _build_row_v2(
                full_path, content,
                False, default_kv_pattern,
                source_to_target
            )
            rows.append(row)

    return rows


def _build_row_v2(full_path: Dict, content: str,
                   extraction_enabled: bool, kv_pattern: str,
                   source_to_target: Dict) -> Dict:
    """构建单行数据（新版本：只输出映射表中配置的字段）"""
    import re

    row = {}

    # 1. 先提取原始字段
    raw_fields = {}

    # 添加标题路径字段（可选）
    for lvl, txt in full_path.items():
        raw_fields[f'L{lvl}'] = txt

    # 字段提取：从内容中提取键值对
    if extraction_enabled and content:
        try:
            matches = re.findall(kv_pattern, content, re.MULTILINE | re.DOTALL)
            for match in matches:
                if len(match) >= 2:
                    key = match[0].strip()
                    value = match[1].strip()
                    raw_fields[key] = value
        except re.error:
            pass

    # 2. 只输出映射表中配置的字段
    for source, target in source_to_target.items():
        if source in raw_fields:
            row[target] = raw_fields[source]
        # 如果源字段不存在，目标列值保持为空（不设置）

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


def _build_row(current_path: Dict, level_to_column: Dict, level: int, text: str,
               content: str, content_col: str, content_format: str,
               extraction_enabled: bool, kv_pattern: str,
               marker_enabled: bool, marker_patterns: List[str],
               marker_col: str, marker_value: str) -> Dict:
    """构建单行数据"""
    import re

    row = {}

    # 填充字段映射（标题层级）
    for lvl, col_name in level_to_column.items():
        if lvl in current_path:
            row[col_name] = current_path[lvl]

    # 字段提取：从内容中提取键值对
    if extraction_enabled and content:
        try:
            matches = re.findall(kv_pattern, content, re.MULTILINE | re.DOTALL)
            for match in matches:
                if len(match) >= 2:
                    key = match[0].strip()
                    value = match[1].strip()
                    row[key] = value
        except re.error:
            pass

    # 填充内容列（仅当未启用字段提取，或 content_col 未被提取覆盖时）
    if content_col and content_col not in row:
        if not extraction_enabled:
            row[content_col] = content

    # 检查问题标记
    if marker_enabled:
        has_marker = False
        check_text = text + ' ' + content
        for pattern in marker_patterns:
            if pattern in check_text:
                has_marker = True
                break
        row[marker_col] = marker_value if has_marker else ''

    return row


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
