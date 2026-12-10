"""将当前列表导出为 CSV 或带格式的 Excel。"""

import csv
from pathlib import Path

from .config import FIELDS


def safe_text(value):
    # 防止姓名、院系等文字被电子表格软件当成公式执行。
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export_scores(students, destination):
    destination = Path(destination)
    if destination.suffix.lower() == ".xlsx":
        _export_excel(students, destination)
    elif destination.suffix.lower() == ".csv":
        with destination.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(label for _, label in FIELDS)
            writer.writerows(tuple(safe_text(value) for value in student.as_tuple()) for student in students)
    else:
        raise ValueError("请使用 .xlsx 或 .csv 文件扩展名。")


def _export_excel(students, destination):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.worksheet.table import Table, TableStyleInfo
    except ImportError:
        raise RuntimeError("Excel 导出需要 openpyxl，请运行 python -m pip install openpyxl；也可选择 CSV 格式。") from None

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "学生成绩"
    sheet.append([label for _, label in FIELDS])
    for student in students:
        sheet.append([safe_text(value) for value in student.as_tuple()])
    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor="245BE4")
        cell.font = Font(name="微软雅黑", color="FFFFFF", bold=True, size=11)
        cell.alignment = Alignment(horizontal="center", vertical="center")
    sheet.row_dimensions[1].height = 30
    widths = (22, 16, 30, 16, 16, 16, 20)
    for column, width in zip("ABCDEFG", widths):
        sheet.column_dimensions[column].width = width
    for row in sheet.iter_rows(min_row=2):
        sheet.row_dimensions[row[0].row].height = 24
        for cell in row:
            cell.font = Font(name="微软雅黑", size=11)
            cell.alignment = Alignment(horizontal="center", vertical="center")
        row[0].number_format = "@"
        for cell in row[3:]:
            cell.number_format = "0.00"
    if students:
        table = Table(displayName="StudentScores", ref=f"A1:G{sheet.max_row}")
        table.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium2", showFirstColumn=False,
            showLastColumn=False, showRowStripes=True, showColumnStripes=False,
        )
        sheet.add_table(table)
    sheet.freeze_panes = "D2"
    sheet.sheet_view.showGridLines = False
    workbook.save(destination)
