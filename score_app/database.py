"""数据库连接与建表。所有连接均在操作后关闭，写入失败自动回滚。"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

# 学生的提交模块写完后，要存到数据库里，这里写数据库的相关配置
class Database:
    def __init__(self, backend="sqlite", path=None, **options):
        self.backend = backend
        self.path = Path(path) if path else None
        self.options = options
    """上下文管理器"""
    @contextmanager
    def connect(self):
        """供 with 使用：正常完成提交，发生异常回滚，最后关闭连接。"""
        if self.backend == "mysql":
            try:
                import pymysql
            except ImportError:
                raise RuntimeError("MySQL 模式需要安装 PyMySQL：python -m pip install PyMySQL") from None
            connection = pymysql.connect(
                **self.options, charset="utf8mb4", connect_timeout=5,
                read_timeout=10, write_timeout=10,
            )
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(self.path, timeout=10)
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def execute(self, sql, params=(), fetch=False):
        """集中执行 SQL；fetch=True 返回记录，否则返回受影响行数。"""
        if self.backend == "mysql":
            sql = sql.replace("?", "%s")
        with self.connect() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(sql, tuple(params))
                return cursor.fetchall() if fetch else cursor.rowcount
            finally:
                cursor.close()

    def initialize(self):
        """初始化数据库，创建表。"""
        # 兼容原项目的 student_sore、teacher_login 表名及列名。
        statements = (
            """CREATE TABLE IF NOT EXISTS student_sore (
                stuno VARCHAR(20) PRIMARY KEY,
                stuname VARCHAR(20) NOT NULL,
                college VARCHAR(30) NOT NULL,
                score DECIMAL(5,2) NOT NULL,
                avgscore DECIMAL(5,2) NOT NULL,
                teacher_rating DECIMAL(5,2) NOT NULL,
                total_score DECIMAL(5,2) NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS teacher_login (
                loginname VARCHAR(20) PRIMARY KEY,
                loginpwd VARCHAR(255) NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS app_teacher_credentials (
                loginname VARCHAR(20) PRIMARY KEY,
                password_hash VARCHAR(255) NOT NULL
            )""",
        )
        for sql in statements:
            self.execute(sql)
