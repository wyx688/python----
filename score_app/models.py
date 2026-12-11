"""数据模型与输入校验，不依赖界面或数据库。"""

import math
import re
from dataclasses import dataclass
from typing import Mapping

from .config import FIELDS


class ValidationError(ValueError):      #自定义一个异常状态，值错误异常
    """输入校验失败时抛出的异常。"""
    pass





@dataclass(frozen=True)     # 装饰器：冻结对象，不允许修改属性，防止作弊
class Student:
    """一条学生成绩记录；dataclass 自动生成初始化等常用方法。"""
    """学号、姓名、院系、课程成绩、平均成绩、教师评分、总评成绩。数据类型统一定义"""
    student_no: str
    name: str
    college: str
    course_score: float
    average_score: float
    teacher_rating: float
    total_score: float


    """校验模块，AI一下"""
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
    """确保数据的不可更改，把数据转换成元组"""
    def as_tuple(self) -> tuple:
        return (
            self.student_no, self.name, self.college, self.course_score,
            self.average_score, self.teacher_rating, self.total_score,
        )
    """界面显示的数据格式化，保留两位小数"""
    def display_values(self) -> tuple:
        return self.as_tuple()[:3] + tuple(f"{v:.2f}" for v in self.as_tuple()[3:])
    # 文本加载时的显示格式化，数据保留两位小数

    @property
    def level(self) -> str:
        """按综合测评总分换算等级，只用于展示，不写回数据库。"""
        score = self.total_score
        if score >= 90:
            return "优秀"
        if score >= 80:
            return "良好"
        if score >= 70:
            return "中等"
        if score >= 60:
            return "及格"
        return "不及格"