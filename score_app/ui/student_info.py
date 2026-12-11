"""学生信息系统：在成绩列表里点击学生，查看基本信息与成绩构成。"""

import tkinter as tk
from tkinter import ttk

from ..config import FIELDS
from .theme import BORDER, FONT, MUTED, NAVY, PRIMARY, WHITE

# 等级对应的展示色，只影响配色，不参与任何计算。
LEVEL_COLORS = {
    "优秀": "#1F9D6B",
    "良好": "#2F7FBF",
    "中等": "#C18A2C",
    "及格": "#B07A1E",
    "不及格": "#C23E4A",
}
SCORE_FIELDS = FIELDS[3:6]         # 课程成绩、考试平均分、教师评分（总分单独展示）


class StudentInfoWindow(tk.Toplevel):
    """一个学生的信息卡；可左右切换，不必反复回到列表。"""

    def __init__(self, parent, service, student_no, handle_error=None):
        super().__init__(parent)
        self.service = service
        self.handle_error = handle_error
        self.profile = None
        self.numbers = []
        self.index = 0
        self.title("学生信息系统")
        self.configure(background=WHITE)
        self.geometry("560x700")
        self.fitted = False
        self.transient(parent)
        self.container = tk.Frame(self, bg=WHITE)
        self.container.pack(fill="both", expand=True)
        self.load(student_no)
        self.focus_set()

    # ---------- 数据 ----------

    def load(self, student_no):
        """读取该生的档案；记录被别人删掉时给出提示并关闭窗口。"""
        try:
            self.profile = self.service.profile(student_no)
        except Exception as error:
            if self.handle_error:
                self.handle_error(error)
            self.destroy()
            return
        self.numbers = self.profile["ordered_numbers"]
        self.index = self.numbers.index(student_no) if student_no in self.numbers else 0
        self.title(f"学生信息系统 · {self.profile['student'].name}")
        self.render()
        self._fit()

    def _fit(self):
        """按内容高度定窗口大小，避免最后一张卡片或底部按钮被裁掉。"""
        self.update_idletasks()
        height = self.container.winfo_reqheight()
        height = max(660, min(height, self.winfo_screenheight() - 90))
        self.geometry(f"560x{height}")
        if not self.fitted:
            self.minsize(520, min(height, 660))
            self.fitted = True

    def step(self, offset):
        """按排名顺序切换上一位 / 下一位。"""
        index = self.index + offset
        if 0 <= index < len(self.numbers):
            self.load(self.numbers[index])

    # ---------- 画面 ----------

    def render(self):
        for child in self.container.winfo_children():
            child.destroy()
        student = self.profile["student"]

        header = tk.Frame(self.container, bg=NAVY, padx=22, pady=16)
        header.pack(fill="x")
        avatar = tk.Canvas(header, width=56, height=56, bg=NAVY, highlightthickness=0)
        avatar.create_oval(2, 2, 54, 54, fill=PRIMARY, outline="")
        avatar.create_text(28, 28, text=(student.name[:1] or "?"), fill=WHITE,
                           font=(FONT, 20, "bold"))
        avatar.pack(side="left", padx=(0, 16))
        titles = tk.Frame(header, bg=NAVY)
        titles.pack(side="left", fill="x", expand=True)
        tk.Label(titles, text=student.name, bg=NAVY, fg=WHITE, anchor="w",
                 font=(FONT, 18, "bold")).pack(fill="x")
        tk.Label(titles, text=f"学号 {student.student_no}  ·  {student.college}",
                 bg=NAVY, fg="#C7D5F3", anchor="w", font=(FONT, 10)).pack(fill="x", pady=(4, 0))

        body = tk.Frame(self.container, bg=WHITE, padx=22, pady=14)
        body.pack(fill="both", expand=True)
        self._text_card(body, "基本信息", [
            ("学号", student.student_no),
            ("姓名", student.name),
            ("院系", student.college),
            ("成绩等级", self.profile["level"]),
        ])
        self._score_card(body, student)
        self._summary_card(body)

        footer = tk.Frame(self.container, bg=WHITE, padx=22, pady=12)
        footer.pack(fill="x")
        ttk.Button(footer, text="关闭", width=7, command=self.destroy).pack(side="right")
        ttk.Button(footer, text="下一位", width=7, command=lambda: self.step(1),
                   state="normal" if self.index < len(self.numbers) - 1 else "disabled").pack(side="right", padx=8)
        ttk.Button(footer, text="上一位", width=7, command=lambda: self.step(-1),
                   state="normal" if self.index > 0 else "disabled").pack(side="right")
        tk.Label(footer, text=f"第 {self.index + 1} / {len(self.numbers)} 名",
                 bg=WHITE, fg=MUTED, font=(FONT, 9)).pack(side="left")

    def _card(self, parent, title):
        """统一的卡片外壳：标题在上，内容区留给调用者填充。"""
        card = tk.Frame(parent, bg=WHITE, highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="x", pady=(0, 10))
        tk.Label(card, text=title, bg=WHITE, fg="#52627B", anchor="w",
                 font=(FONT, 10, "bold")).pack(fill="x", padx=16, pady=(10, 3))
        content = tk.Frame(card, bg=WHITE)
        content.pack(fill="x", padx=16, pady=(0, 10))
        return content

    def _text_card(self, parent, title, rows):
        content = self._card(parent, title)
        for index, (label, value) in enumerate(rows):
            tk.Label(content, text=label, bg=WHITE, fg=MUTED, anchor="w",
                     font=(FONT, 10)).grid(row=index, column=0, sticky="w", pady=2)
            tk.Label(content, text=value, bg=WHITE, anchor="w",
                     font=(FONT, 10, "bold")).grid(row=index, column=1, sticky="w", padx=(20, 0), pady=2)

    def _score_card(self, parent, student):
        """三项分数用条形图表示，能一眼看出哪一项拖后腿。"""
        content = self._card(parent, "成绩构成")
        for index, (field, label) in enumerate(SCORE_FIELDS):
            value = getattr(student, field)
            tk.Label(content, text=label, bg=WHITE, fg=MUTED, anchor="w", width=10,
                     font=(FONT, 10)).grid(row=index, column=0, sticky="w", pady=4)
            self._bar(content, value).grid(row=index, column=1, sticky="w", padx=(4, 10), pady=4)
            tk.Label(content, text=f"{value:.2f}", bg=WHITE, anchor="e", width=7,
                     font=(FONT, 10, "bold")).grid(row=index, column=2, sticky="e", pady=4)

    def _summary_card(self, parent):
        """综合评价：总分、等级、班级排名、与平均分的差距。"""
        student = self.profile["student"]
        level = self.profile["level"]
        content = self._card(parent, "综合评价")
        head = tk.Frame(content, bg=WHITE)
        head.pack(fill="x", pady=(2, 2))
        tk.Label(head, text=f"{student.total_score:.2f}", bg=WHITE, fg=PRIMARY,
                 font=(FONT, 24, "bold")).pack(side="left")
        tk.Label(head, text=level, bg=LEVEL_COLORS.get(level, PRIMARY), fg=WHITE,
                 padx=10, pady=2, font=(FONT, 9, "bold")).pack(side="left", padx=12, pady=(6, 0))
        delta = self.profile["delta"]
        trend = "高于" if delta >= 0 else "低于"
        tk.Label(content, anchor="w", bg=WHITE, fg=MUTED, font=(FONT, 9),
                 text=f"班级排名 {self.profile['rank']} / {self.profile['count']}　·　"
                      f"{trend}平均分 {abs(delta):.2f} 分（平均 {self.profile['average']:.2f}）",
                 ).pack(fill="x", pady=(4, 0))

    def _bar(self, parent, value):
        width = 190
        canvas = tk.Canvas(parent, width=width, height=8, bg=WHITE, highlightthickness=0)
        canvas.create_rectangle(0, 0, width, 8, fill="#EDF1F8", outline="")
        if value > 0:
            canvas.create_rectangle(0, 0, width * min(value, 100) / 100, 8, fill=PRIMARY, outline="")
        return canvas
