from .models import Student, ValidationError

COLUMNS = "stuno, stuname, college, score, avgscore, teacher_rating, total_score"


def _sql(statement, database):
    """批量写入绕开了 Database.execute，这里补上 MySQL 的占位符替换。"""
    return statement.replace("?", "%s") if database.backend == "mysql" else statement


class StudentRepository:    # 学生的信息储存，添加查询，添加，更改，删除这几个核心功能
    """封装成绩表的增删改查，参数值不直接拼接到 SQL。"""

    def __init__(self, database):
        self.database = database

    def search(self, keyword="") -> list[Student]:
        sql = f"SELECT {COLUMNS} FROM student_sore"
        params = ()
        if keyword:
            # 使用 ! 转义通配符，让 % 和 _ 也作为普通搜索文字。
            keyword = keyword.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            pattern = f"%{keyword}%"
            sql += " WHERE stuno LIKE ? ESCAPE '!' OR stuname LIKE ? ESCAPE '!' OR college LIKE ? ESCAPE '!'"
            params = (pattern, pattern, pattern)
        sql += " ORDER BY stuno"
        return [Student.from_row(row) for row in self.database.execute(sql, params, fetch=True)]

    def find(self, student_no):
        rows = self.database.execute(
            f"SELECT {COLUMNS} FROM student_sore WHERE stuno = ?", (student_no,), fetch=True,
        )
        return Student.from_row(rows[0]) if rows else None

    def add(self, student):
        if self.find(student.student_no):
            raise ValidationError("该学号已存在，请修改学号或选择“保存修改”。")
        self.database.execute(
            f"INSERT INTO student_sore ({COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
            student.as_tuple(),
        )

    def update(self, student):
        if not self.find(student.student_no):
            raise ValidationError("该学生记录已不存在，请刷新列表。")
        self.database.execute(
            """UPDATE student_sore SET stuname = ?, college = ?, score = ?,
               avgscore = ?, teacher_rating = ?, total_score = ? WHERE stuno = ?""",
            student.as_tuple()[1:] + (student.student_no,),
        )

    def add_many(self, students) -> int:
        """批量新增：一个连接只提交一次，中途出错则整批回滚。"""
        if not students:
            return 0
        statement = _sql(
            f"INSERT INTO student_sore ({COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)", self.database,
        )
        with self.database.connect() as connection:
            cursor = connection.cursor()
            try:
                cursor.executemany(statement, [student.as_tuple() for student in students])
                return cursor.rowcount
            finally:
                cursor.close()

    def update_many(self, students) -> int:
        """批量覆盖已有学号的记录，同样整批提交。"""
        if not students:
            return 0
        statement = _sql(
            """UPDATE student_sore SET stuname = ?, college = ?, score = ?,
               avgscore = ?, teacher_rating = ?, total_score = ? WHERE stuno = ?""", self.database,
        )
        with self.database.connect() as connection:
            cursor = connection.cursor()
            try:
                cursor.executemany(
                    statement, [student.as_tuple()[1:] + (student.student_no,) for student in students],
                )
                return cursor.rowcount
            finally:
                cursor.close()

    def delete(self, student_no):
        if not self.database.execute("DELETE FROM student_sore WHERE stuno = ?", (student_no,)):
            raise ValidationError("该学生记录已不存在，请刷新列表。")


class TeacherRepository:    # 教师的信息储存，添加查询密码，添加账号，判断是否存在这几个核心功能
    """封装教师账户查询与保存，兼容原项目的旧账户表。"""

    def __init__(self, database):
        self.database = database

    def hashed_password(self, username):    #创造Hashed_password函数，查询教师的密码
        rows = self.database.execute(
            "SELECT password_hash FROM app_teacher_credentials WHERE loginname = ?",
            (username,), fetch=True,
        )
        return rows[0][0] if rows else None

    def legacy_password(self, username):    # 兼顾以后升级，可以再次查询老的密码表
        rows = self.database.execute(
            "SELECT loginpwd FROM teacher_login WHERE loginname = ?", (username,), fetch=True,
        )
        return rows[0][0] if rows else None

    def exists(self, username):
        return self.hashed_password(username) is not None or self.legacy_password(username) is not None

    def add(self, username, password_hash):
        self.database.execute(
            "INSERT INTO app_teacher_credentials (loginname, password_hash) VALUES (?, ?)",
            (username, password_hash),
        )
