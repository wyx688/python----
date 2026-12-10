"""登录与注册页面：同一主窗口切换页面，避免嵌套事件循环。"""

import tkinter as tk
from tkinter import ttk

from .theme import FONT, NAVY, WHITE


class AuthView(ttk.Frame):
    def __init__(self, parent, on_submit, database_label):
        super().__init__(parent)
        self.on_submit = on_submit
        self.register_mode = False
        self.username = tk.StringVar()
        self.password = tk.StringVar()
        self.confirmation = tk.StringVar()
        self.columnconfigure(0, weight=5)
        self.columnconfigure(1, weight=6)
        self.rowconfigure(0, weight=1)

        hero = tk.Frame(self, bg=NAVY, padx=54, pady=50)
        hero.grid(row=0, column=0, sticky="nsew")
        tk.Label(hero, text="S / SCORE MANAGER", bg=NAVY, fg="#A6C0FF",
                 font=(FONT, 11, "bold"), anchor="w").pack(fill="x")
        center = tk.Frame(hero, bg=NAVY)
        center.pack(expand=True, fill="x")
        tk.Label(center, text="每一份努力\n都值得被看见。", justify="left", anchor="w",
                 bg=NAVY, fg=WHITE, font=(FONT, 29, "bold")).pack(fill="x")
        tk.Label(center, text="学生成绩管理系统", bg=NAVY, fg="#C7D5F3", anchor="w",
                 font=(FONT, 13), pady=22).pack(fill="x")
        for number, title, description in (
            ("01", "集中管理", "学生资料与各项成绩，清晰呈现"),
            ("02", "快速查找", "搜索、排序、统计，一目了然"),
            ("03", "便捷导出", "保存为 Excel 或 CSV，方便整理"),
        ):
            item = tk.Frame(center, bg=NAVY, pady=13)
            item.pack(fill="x")
            tk.Label(item, text=number, bg="#25416F", fg="#BCD0FF", width=3,
                     font=(FONT, 11, "bold"), pady=6).pack(side="left", padx=(0, 16))
            text = tk.Frame(item, bg=NAVY)
            text.pack(side="left")
            tk.Label(text, text=title, bg=NAVY, fg=WHITE, anchor="w",
                     font=(FONT, 11, "bold")).pack(fill="x")
            tk.Label(text, text=description, bg=NAVY, fg="#A8BAD9", anchor="w",
                     font=(FONT, 9)).pack(fill="x", pady=(4, 0))
        tk.Label(hero, text="有序记录 · 从容教学", bg=NAVY, fg="#8299BF",
                 anchor="w", font=(FONT, 10)).pack(fill="x")

        right = ttk.Frame(self, padding=(55, 35))
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        right.rowconfigure(2, weight=1)
        card = ttk.Frame(right, style="Card.TFrame", padding=(36, 32))
        card.grid(row=1, column=0, sticky="ew")
        card.columnconfigure(0, weight=1)
        ttk.Label(card, text="教师工作台", style="CardMuted.TLabel").grid(row=0, column=0, sticky="w")
        self.heading = ttk.Label(card, text="欢迎回来", style="Section.TLabel", font=(FONT, 22, "bold"))
        self.heading.grid(row=1, column=0, sticky="w", pady=(10, 8))
        self.description = ttk.Label(card, text="登录账号，开始管理学生成绩。", style="CardMuted.TLabel")
        self.description.grid(row=2, column=0, sticky="w", pady=(0, 22))
        ttk.Label(card, text="教师账号", style="Card.TLabel").grid(row=3, column=0, sticky="w")
        self.username_entry = ttk.Entry(card, textvariable=self.username)
        self.username_entry.grid(row=4, column=0, sticky="ew", pady=(7, 17))
        ttk.Label(card, text="密码", style="Card.TLabel").grid(row=5, column=0, sticky="w")
        self.password_entry = ttk.Entry(card, textvariable=self.password, show="●")
        self.password_entry.grid(row=6, column=0, sticky="ew", pady=(7, 17))
        self.confirm_label = ttk.Label(card, text="确认密码", style="Card.TLabel")
        self.confirm_label.grid(row=7, column=0, sticky="w")
        self.confirm_entry = ttk.Entry(card, textvariable=self.confirmation, show="●")
        self.confirm_entry.grid(row=8, column=0, sticky="ew", pady=(7, 17))
        self.submit_button = ttk.Button(card, text="登  录", style="Primary.TButton", command=self.submit)
        self.submit_button.grid(row=9, column=0, sticky="ew", pady=(5, 12))
        self.toggle_button = ttk.Button(card, text="首次使用？注册教师账号", command=self.toggle_mode)
        self.toggle_button.grid(row=10, column=0, sticky="ew")
        ttk.Separator(card).grid(row=11, column=0, sticky="ew", pady=22)
        ttk.Label(card, text=database_label, style="CardMuted.TLabel").grid(row=12, column=0, sticky="w")
        self.confirm_label.grid_remove()
        self.confirm_entry.grid_remove()
        for entry in (self.username_entry, self.password_entry, self.confirm_entry):
            entry.bind("<Return>", self.submit)
        self.after_idle(self.username_entry.focus_set)

    def toggle_mode(self):
        self.register_mode = not self.register_mode
        self.password.set("")
        self.confirmation.set("")
        if self.register_mode:
            self.heading.configure(text="创建教师账号")
            self.description.configure(text="设置账号与密码，建立自己的工作台。")
            self.submit_button.configure(text="注  册")
            self.toggle_button.configure(text="已有账号？返回登录")
            self.confirm_label.grid()
            self.confirm_entry.grid()
        else:
            self.heading.configure(text="欢迎回来")
            self.description.configure(text="登录账号，开始管理学生成绩。")
            self.submit_button.configure(text="登  录")
            self.toggle_button.configure(text="首次使用？注册教师账号")
            self.confirm_label.grid_remove()
            self.confirm_entry.grid_remove()
        self.username_entry.focus_set()

    def submit(self, _event=None):
        self.on_submit(self.register_mode, self.username.get(), self.password.get(), self.confirmation.get())
