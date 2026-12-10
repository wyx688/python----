"""数据模型与输入校验，不依赖界面或数据库。"""

import math
import re
from dataclasses import dataclass
from typing import Mapping

from .config import FIELDS


class ValidationError(ValueError):
    """可以直接显示给用户的输入错误。"""


@dataclass(frozen=True)
class Student:
    """一条学生成绩记录；dataclass 自动生成初始化等常用方法。"""

    student_no: str
    name: str
    college: str
    course_score: float
    average_score: float
    teacher_rating: float
    total_score: float

    @classmethod
    def from_form(cls, values: Mapping[str, str]) -> "Student":
        """把表单字符串转换为学生对象，发现问题则抛出校验异常。"""
        student_no = str(values.get("student_no", "")).strip()
        name = str(values.get("name", "")).strip()
        college = str(values.get("college", "")).strip()
        if not re.fullmatch(r"[0-9]{1,20}", student_no):
            raise ValidationError("学号须为 1～20 位数字，可保留开头的 0。")
        if not name or len(name) > 20:
            raise ValidationError("姓名不能为空，且不能超过 20 个字符。")
        if not college or len(college) > 30:
            raise ValidationError("院系不能为空，且不能超过 30 个字符。")
        scores = []
        for field, label in FIELDS[3:]:
            try:
                score = float(str(values.get(field, "")).strip())
            except (ValueError, TypeError):
                raise ValidationError(f"{label}须填写 0～100 的数字。") from None
            if not math.isfinite(score) or not 0 <= score <= 100:
                raise ValidationError(f"{label}须在 0～100 之间。")
            scores.append(round(score, 2))
        return cls(student_no, name, college, *scores)

    @classmethod
    def from_row(cls, row) -> "Student":
        return cls(str(row[0]), str(row[1]), str(row[2]), *(float(v) for v in row[3:]))

    def as_tuple(self) -> tuple:
        return (
            self.student_no, self.name, self.college, self.course_score,
            self.average_score, self.teacher_rating, self.total_score,
        )

    def display_values(self) -> tuple:
        return self.as_tuple()[:3] + tuple(f"{v:.2f}" for v in self.as_tuple()[3:])
