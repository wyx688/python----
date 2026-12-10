"""集中编写参数化 SQL；界面和业务层不直接访问数据库。"""

from .models import Student, ValidationError

COLUMNS = "stuno, stuname, college, score, avgscore, teacher_rating, total_score"


class StudentRepository:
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

    def delete(self, student_no):
        if not self.database.execute("DELETE FROM student_sore WHERE stuno = ?", (student_no,)):
            raise ValidationError("该学生记录已不存在，请刷新列表。")


class TeacherRepository:
    """封装教师账户查询与保存，兼容原项目的旧账户表。"""

    def __init__(self, database):
        self.database = database

    def hashed_password(self, username):
        rows = self.database.execute(
            "SELECT password_hash FROM app_teacher_credentials WHERE loginname = ?",
            (username,), fetch=True,
        )
        return rows[0][0] if rows else None

    def legacy_password(self, username):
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
