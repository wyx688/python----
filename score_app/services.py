"""与tk界面无关，专注于业务逻辑和数据处理。"""
"""底层逻辑的改写，避免直接保存明文密码，使用哈希和盐。"""


import hashlib
import hmac
import secrets

from .models import Student, ValidationError

# 之前提到过的Hash算法和盐的使用，确保密码安全存储。

#加盐。
def hash_password(password):
    """每个密码生成随机盐和哈希，避免直接保存新密码明文。"""
    salt = secrets.token_hex(16)
    iterations = 260_000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations)
    return f"pbkdf2_sha256${iterations}${salt}${digest.hex()}"

# 验证密码。（去盐）
def verify_password(password, encoded):
    """用已保存的盐重新计算输入密码的哈希，并进行比较。"""
    try:
        method, iterations, salt, expected = encoded.split("$")
        if method != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations),
        )
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, TypeError):
        return False


class AuthService:
    """注册与登录规则，与界面控件无关。"""

    def __init__(self, repository):
        self.repository = repository

    # 注册
    def register(self, username, password, confirmation):
        username = username.strip()
        if not username or len(username) > 20:
            raise ValidationError("账号须为 1～20 个字符。")
        if not 6 <= len(password) <= 128 or not password.strip():
            raise ValidationError("密码须为 6～128 个字符，且不能全为空格。")
        if password != confirmation:
            raise ValidationError("两次输入的密码不一致。")
        if self.repository.exists(username):
            raise ValidationError("该账号已注册，请直接登录或更换账号。")
        self.repository.add(username, hash_password(password))
        return username

    # 登录
    def login(self, username, password):
        username = username.strip()
        if not username or not password:
            raise ValidationError("请输入账号和密码。")
        encoded = self.repository.hashed_password(username)
        if encoded:
            valid = verify_password(password, encoded)
        else:
            legacy = self.repository.legacy_password(username)
            valid = legacy is not None and hmac.compare_digest(
                password.encode("utf-8"), str(legacy).encode("utf-8"),
            )
            if valid:
                # 老账户首次登录后，后续认证改用独立表中的哈希密码。
                self.repository.add(username, hash_password(password))
        if not valid:
            raise ValidationError("账号或密码不正确。")
        return username

"""建立一个黑箱，界面只需要调用服务类的接口，不需要知道内部实现细节。"""

class ScoreService:
    """协调输入校验和数据库操作，界面无需知道 SQL 怎么写。"""

    def __init__(self, repository):
        self.repository = repository

    def search(self, keyword=""):
        return self.repository.search(keyword.strip())

    def add(self, values):
        # 先把输入字符串转成经过校验的 Student，再写入数据库。
        student = Student.from_form(values)
        self.repository.add(student)
        return student

    def update(self, values, selected_no):
        student = Student.from_form(values)
        if student.student_no != selected_no:
            raise ValidationError("修改时请保持学号不变；若需新学号，请新增记录。")
        self.repository.update(student)
        return student

    def delete(self, student_no):
        self.repository.delete(student_no)

    def import_students(self, batch, overwrite=False):
        """把解析好的批次写进数据库：学号已存在的按 overwrite 覆盖或跳过。

        先查一次现有学号，再分两批集中写入，避免逐条查询、逐条提交。
        """
        existing = {student.student_no for student in self.repository.search("")}
        additions, replacements, skipped = [], [], []
        for student in batch.students:
            if student.student_no in existing:
                if overwrite:
                    replacements.append(student)
                else:
                    skipped.append(student)
            else:
                additions.append(student)
                existing.add(student.student_no)
        if additions:
            self.repository.add_many(additions)
        if replacements:
            self.repository.update_many(replacements)
        return {
            "added": len(additions),
            "updated": len(replacements),
            "skipped": len(skipped),
            "issues": list(batch.issues),
            "notes": list(batch.notes),
            "skipped_numbers": [student.student_no for student in skipped],
        }

    def profile(self, student_no):
        """汇总某个学生的基本信息、等级与班级排名，供“学生信息系统”窗口使用。"""
        students = self.repository.search("")
        target = next((student for student in students if student.student_no == student_no), None)
        if target is None:
            raise ValidationError("该学生的记录已不存在，请刷新列表。")
        ordered = sorted(students, key=lambda student: (-student.total_score, student.student_no))
        average = sum(student.total_score for student in students) / len(students)
        return {
            "student": target,
            "rank": ordered.index(target) + 1,
            "count": len(students),
            "average": average,
            "delta": target.total_score - average,
            "level": target.level,
            "ordered_numbers": [student.student_no for student in ordered],
        }

    @staticmethod
    def statistics(students):
        """统计传入列表，因此搜索后的卡片只反映当前查询结果。"""
        count = len(students)
        scores = [student.total_score for student in students]
        return {
            "count": count,
            "average": sum(scores) / count if count else None,
            "highest": max(scores) if count else None,
            "pass_rate": sum(score >= 60 for score in scores) / count * 100 if count else None,
        }
