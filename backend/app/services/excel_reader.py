"""Excel 读写服务

提供 Excel 文件的读取和写入功能，用于共享文档的在线编辑。
"""

from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from typing import List, Dict, Any, Optional


class ExcelReader:
    """Excel 读取器"""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.workbook = load_workbook(file_path)

    def read(self) -> Dict:
        """
        读取 Excel 内容

        Returns:
            {
                'sheets': [
                    {
                        'name': 'Sheet1',
                        'columns': ['序号', '问题描述', ...],
                        'rows': [
                            {'序号': 1, '问题描述': 'xxx', ...},
                            ...
                        ]
                    }
                ]
            }
        """
        result = {'sheets': []}

        for sheet_name in self.workbook.sheetnames:
            sheet = self.workbook[sheet_name]

            # 获取最大列数
            max_col = sheet.max_column
            max_row = sheet.max_row

            # 读取表头
            columns = []
            for col_idx in range(1, max_col + 1):
                cell = sheet.cell(row=1, column=col_idx)
                columns.append(str(cell.value) if cell.value is not None else f'列{col_idx}')

            # 读取数据行
            rows = []
            for row_idx in range(2, max_row + 1):
                row_data = {}
                for col_idx in range(1, max_col + 1):
                    col_name = columns[col_idx - 1]
                    cell = sheet.cell(row=row_idx, column=col_idx)
                    row_data[col_name] = cell.value
                rows.append(row_data)

            result['sheets'].append({
                'name': sheet_name,
                'columns': columns,
                'rows': rows
            })

        return result


class ExcelWriter:
    """Excel 写入器"""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.workbook = load_workbook(file_path)

    def write(self, rows: List[Dict], sheet_name: str = None):
        """
        写入数据行

        Args:
            rows: 数据行列表，每个元素是一个字典
            sheet_name: 工作表名称，默认使用活动工作表
        """
        sheet = self.workbook[sheet_name] if sheet_name else self.workbook.active

        # 获取列名（从第一行）
        columns = []
        max_col = sheet.max_column
        for col_idx in range(1, max_col + 1):
            cell = sheet.cell(row=1, column=col_idx)
            columns.append(str(cell.value) if cell.value is not None else f'列{col_idx}')

        # 写入数据
        for row_idx, row_data in enumerate(rows, 2):
            for col_idx, col_name in enumerate(columns, 1):
                value = row_data.get(col_name, '')
                cell = sheet.cell(row=row_idx, column=col_idx, value=value)
                # 保持边框样式
                cell.border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )
                cell.alignment = Alignment(vertical='center', wrap_text=True)

        # 保存
        self.workbook.save(self.file_path)

    def add_row(self, row_data: Dict, sheet_name: str = None):
        """
        添加一行数据

        Args:
            row_data: 数据字典
            sheet_name: 工作表名称
        """
        sheet = self.workbook[sheet_name] if sheet_name else self.workbook.active

        # 获取列名
        columns = []
        max_col = sheet.max_column
        for col_idx in range(1, max_col + 1):
            cell = sheet.cell(row=1, column=col_idx)
            columns.append(str(cell.value) if cell.value is not None else f'列{col_idx}')

        # 找到下一个空行
        next_row = sheet.max_row + 1

        # 写入数据
        for col_idx, col_name in enumerate(columns, 1):
            value = row_data.get(col_name, '')
            cell = sheet.cell(row=next_row, column=col_idx, value=value)
            cell.border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            cell.alignment = Alignment(vertical='center', wrap_text=True)

        # 自动填充序号
        if '序号' in columns:
            seq_col_idx = columns.index('序号') + 1
            cell = sheet.cell(row=next_row, column=seq_col_idx, value=next_row - 1)

        self.workbook.save(self.file_path)

    def delete_row(self, row_index: int, sheet_name: str = None):
        """
        删除指定行

        Args:
            row_index: 行号（1-based，不包括表头）
            sheet_name: 工作表名称
        """
        sheet = self.workbook[sheet_name] if sheet_name else self.workbook.active

        # 删除行（+1 因为 row_index 不包括表头）
        sheet.delete_rows(row_index + 1)

        self.workbook.save(self.file_path)
