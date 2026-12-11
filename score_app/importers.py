"""解析 Excel / CSV 文件，得到待导入的学生记录。

这一层只负责“读文件 + 转成 Student”，不碰数据库；
写入、去重、覆盖策略由 ScoreService 决定，界面只负责展示 ImportBatch。
"""

import csv
from dataclasses import dataclass, field
from pathlib import Path

from .config import FIELDS
from .models import Student, ValidationError

# 兼容常见的表头写法：比较时统一去掉空格、括号和标点，只保留汉字与字母数字。
COLUMN_ALIASES = {
    "student_no": ("学号", "学生学号", "学生编号", "编号", "stuno", "studentno", "student_no", "id"),
    "name": ("姓名", "学生姓名", "名字", "stuname", "name"),
    "college": ("院系", "学院", "所在院系", "系别", "college", "department", "dept"),
    "course_score": ("课程成绩", "课程分", "课程分数", "score", "coursescore", "course_score"),
    "average_score": ("考试平均分", "平均分", "平均成绩", "avgscore", "averagescore", "average_score", "avg"),
    "teacher_rating": ("教师评分", "教师评价", "评分", "teacherrating", "teacher_rating", "rating"),
    "total_score": ("综合测评总分", "总分", "总成绩", "总评成绩", "总评", "totalscore", "total_score", "total"),
}

SUPPORTED_SUFFIXES = (".xlsx", ".xlsm", ".csv")
REQUIRED_FIELDS = ("student_no", "name", "college")
SCORE_FIELDS = tuple(name for name, _ in FIELDS[3:])
MAX_ROWS = 20_000          # 防止误拖一个巨大的文件把界面卡死

def _normalize(text) -> str:
    """统一表头写法：转小写并只保留汉字与字母数字。"""
    return "".join(ch for ch in str(text or "").strip().lower() if ch.isalnum())


_ALIAS_INDEX = {}
for _field, _names in COLUMN_ALIASES.items():
    for _name in _names:
        _ALIAS_INDEX[_normalize(_name)] = _field


@dataclass
class RowIssue:
    """一条无法导入的记录，行号对应用户在 Excel 里看到的行号。"""
    row: int
    message: str


@dataclass
class ImportBatch:
    """一次解析的结果：能导入的学生、有问题的行、以及需要提醒的说明。"""
    students: list = field(default_factory=list)
    issues: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    source: str = ""
    sheet: str = ""

    @property
    def total_rows(self) -> int:
        return len(self.students) + len(self.issues)


def accepts(path) -> bool:
    """判断扩展名是否受支持；.xls 需要用户先另存为 .xlsx。"""
    return Path(path).suffix.lower() in SUPPORTED_SUFFIXES


def _cell_text(value) -> str:
    """把单元格转成字符串：整数型浮点去掉 .0，避免学号变成 2024001.0。"""
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(int(value))
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _read_rows(path: Path) -> tuple:
    """返回 (工作表名称, 二维单元格列表)。Excel 与 CSV 都统一成这个形状。"""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return path.stem, _read_csv_rows(path)
    if suffix in (".xlsx", ".xlsm"):
        return _read_excel_rows(path)
    raise ValueError(f"暂不支持 {suffix} 格式，请使用 .xlsx 或 .csv 文件。")


def _read_csv_rows(path: Path) -> list:
    raw = path.read_bytes()
    text = None
    for encoding in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("无法识别 CSV 的编码，请另存为 UTF-8 或 GBK 后再试。")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = [row for row in csv.reader(text.splitlines(), dialect)]
    return [list(row) for row in rows[:MAX_ROWS]]


def _read_excel_rows(path: Path) -> tuple:
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise RuntimeError("读取 Excel 需要 openpyxl，请运行 python -m pip install openpyxl；也可导出为 CSV 再导入。") from None
    workbook = load_workbook(filename=str(path), read_only=True, data_only=True)
    try:
        # 取第一张能找到表头的工作表，兼容“说明页 + 数据页”的工作簿。
        for sheet in workbook.worksheets:
            rows = []
            for index, row in enumerate(sheet.values):
                if index >= MAX_ROWS:
                    break
                rows.append([_cell_text(value) for value in row])
            if _locate_header(rows) is not None:
                return sheet.title, rows
        first = workbook.worksheets[0]
        rows = [[_cell_text(value) for value in row] for row in first.values]
        return first.title, rows[:MAX_ROWS]
    finally:
        workbook.close()


def _locate_header(rows: list):
    """在前 10 行里找表头行：命中的已知列名最多的一行。返回 (行下标, 列映射)。"""
    best = None
    for index, row in enumerate(rows[:10]):
        mapping = {}
        for column, cell in enumerate(row):
            field_name = _ALIAS_INDEX.get(_normalize(cell))
            if field_name and field_name not in mapping:
                mapping[field_name] = column
        if len(mapping) >= 2 and (best is None or len(mapping) > len(best[1])):
            best = (index, mapping)
    return best


def _build_values(mapping: dict, row: list) -> dict:
    values = {}
    for name, _label in FIELDS:
        column = mapping.get(name)
        values[name] = row[column] if column is not None and column < len(row) else ""
    if not values["student_no"]:
        values["student_no"] = ""
    return values


def parse_file(path) -> ImportBatch:
    """解析文件；结构性错误（找不到表头、缺少必填列）直接抛出 ValueError。"""
    path = Path(path)
    if not path.is_file():
        raise ValueError("找不到该文件，可能已被移动或删除。")
    if not accepts(path):
        raise ValueError("只支持 .xlsx / .xlsm / .csv 文件；老式 .xls 请先另存为 .xlsx。")

    sheet_name, rows = _read_rows(path)
    located = _locate_header(rows)
    if located is None:
        raise ValueError("没有找到表头行，请确认第一行是“学号 / 姓名 / 院系 / 课程成绩”等列名。")
    header_index, mapping = located

    missing = [label for name, label in FIELDS if name in REQUIRED_FIELDS and name not in mapping]
    if missing:
        raise ValueError("缺少必需的列：" + "、".join(missing) + "。请检查表头后再导入。")

    batch = ImportBatch(source=path.name, sheet=sheet_name)
    absent = [label for name, label in FIELDS if name not in mapping]
    if absent:
        batch.notes.append("文件缺少列：" + "、".join(absent) + "，这些列按 0 分导入。")

    seen = {}
    for offset, row in enumerate(rows[header_index + 1:], start=header_index + 2):
        if not any(str(cell).strip() for cell in row):
            continue                                   # 整行为空，直接跳过
        values = _build_values(mapping, row)
        for name in SCORE_FIELDS:
            if not str(values.get(name, "")).strip():
                values[name] = "0"                      # 缺列/空格按 0 处理，避免整行被丢弃
        student_no = str(values["student_no"]).strip()
        if student_no in seen:
            batch.issues.append(RowIssue(offset, f"学号 {student_no} 与第 {seen[student_no]} 行重复。"))
            continue
        try:
            student = Student.from_form(values)
        except ValidationError as error:
            batch.issues.append(RowIssue(offset, str(error)))
            continue
        seen[student.student_no] = offset
        batch.students.append(student)

    if not batch.students and not batch.issues:
        raise ValueError("文件里没有数据行，请在表头下方填写学生记录。")
    return batch
