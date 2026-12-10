"""统一管理路径与数据库配置，不在代码中保存数据库密码。"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "student_scores.db"
APP_TITLE = "学生成绩管理系统"
FIELDS = (
    ("student_no", "学号"),
    ("name", "姓名"),
    ("college", "院系"),
    ("course_score", "课程成绩"),
    ("average_score", "考试平均分"),
    ("teacher_rating", "教师评分"),
    ("total_score", "综合测评总分"),
)


def database_options() -> dict:
    """默认 SQLite；设置 SCORE_DB_BACKEND=mysql 可连接原项目数据库。"""
    backend = os.getenv("SCORE_DB_BACKEND", "sqlite").lower()
    if backend not in {"sqlite", "mysql"}:
        raise ValueError("SCORE_DB_BACKEND 只能设置为 sqlite 或 mysql。")
    return {
        "backend": backend,
        "path": DATABASE_PATH,
        "host": os.getenv("SCORE_DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("SCORE_DB_PORT", "3306")),
        "user": os.getenv("SCORE_DB_USER", "root"),
        "password": os.getenv("SCORE_DB_PASSWORD", ""),
        "database": os.getenv("SCORE_DB_NAME", "school"),
    }
