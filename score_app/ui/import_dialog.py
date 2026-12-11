"""导入预览窗口：确认哪些记录会写入、哪些行有问题，再决定是否覆盖同号记录。"""

import tkinter as tk
from tkinter import ttk

from ..config import FIELDS
from .theme import BORDER, FONT, MUTED, NAVY, PRIMARY, WHITE

PREVIEW_LIMIT = 300        # 预览只画这么多行，数据本身不受限制


class ImportDialog(tk.Toplevel):
    """展示 ImportBatch；点“确认导入”后调用 service 写入，再回调 on_done。"""

    def __init__(self, parent, batch, service, handle_error, on_done):
        super().__init__(parent)
        self.batch = batch
        self.service = service
        self.handle_error = handle_error
        self.on_done = on_done
        self.overwrite = tk.StringVar(value="skip")
        self.title(f"导入预览 · {batch.source}")
        self.configure(background=WHITE)
        self.geometry(f"{860}x{640}")
        self.minsize(760, 520)
        self.transient(parent)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._build_header()
        self._build_tabs()
        self._build_footer()
        self.grab_set()          # 模态：确认或取消之前不回到主界面
        self.focus_set()

    # ---------- 界面 ----------

    def _build_header(self):
        header = tk.Frame(self, bg=NAVY, padx=22, pady=16)
        header.grid(row=0, column=0, sticky="ew")
        tk.Label(header, text="导入预览", bg=NAVY, fg=WHITE, anchor="w",
                 font=(FONT, 15, "bold")).pack(fill="x")
        detail = f"{self.batch.source}"
        if self.batch.sheet:
            detail += f"　·　工作表「{self.batch.sheet}」"
        detail += f"　·　共 {self.batch.total_rows} 行数据"
        tk.Label(header, text=detail, bg=NAVY, fg="#C7D5F3", anchor="w",
                 font=(FONT, 9)).pack(fill="x", pady=(4, 0))
        summary = f"可导入 {len(self.batch.students)} 条　·　需检查 {len(self.batch.issues)} 条"
        tk.Label(header, text=summary, bg=NAVY, fg="#A6C0FF", anchor="w",
                 font=(FONT, 10, "bold")).pack(fill="x", pady=(8, 0))

    def _build_tabs(self):
        wrapper = tk.Frame(self, bg=WHITE, padx=18, pady=12)
        wrapper.grid(row=2, column=0, sticky="nsew")
        wrapper.columnconfigure(0, weight=1)
        wrapper.rowconfigure(1, weight=1)
        if self.batch.notes:
            tk.Label(wrapper, text="　".join(self.batch.notes), bg="#FFF7E6", fg="#8A6116",
                     anchor="w", padx=10, pady=6, font=(FONT, 9)).grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.notebook = ttk.Notebook(wrapper)
        self.notebook.grid(row=1, column=0, sticky="nsew")
        self.preview = self._tree_tab(
            [("student_no", "学号", 100), ("name", "姓名", 80), ("college", "院系", 170),
             ("course_score", "课程成绩", 95), ("average_score", "考试平均分", 105),
             ("teacher_rating", "教师评分", 95), ("total_score", "综合测评总分", 120)],
            "数据预览",
        )
        for index, student in enumerate(self.batch.students[:PREVIEW_LIMIT]):
            self.preview.insert("", "end", iid=student.student_no, values=student.display_values(),
                                tags=("even" if index % 2 == 0 else "odd",))

        self.issues = self._tree_tab([("row", "行号", 80), ("message", "原因", 700)], "问题行")
        for index, issue in enumerate(self.batch.issues):
            self.issues.insert("", "end", values=(issue.row, issue.message),
                               tags=("even" if index % 2 == 0 else "odd",))
        if len(self.batch.students) > PREVIEW_LIMIT:
            self.notebook.tab(0, text=f"数据预览（前 {PREVIEW_LIMIT} 条）")

    def _tree_tab(self, columns, title):
        frame = tk.Frame(self.notebook, bg=WHITE)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        tree = ttk.Treeview(frame, columns=[name for name, _, _ in columns], show="headings",
                            selectmode="browse")
        for name, label, width in columns:
            tree.heading(name, text=label)
            tree.column(name, width=width, minwidth=60, anchor="w" if name == "message" else "center")
        tree.tag_configure("even", background=WHITE)
        tree.tag_configure("odd", background="#F7F9FD")
        tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=scroll.set)
        self.notebook.add(frame, text=title)
        return tree

    def _build_footer(self):
        footer = tk.Frame(self, bg=WHITE, padx=18, pady=14,
                          highlightthickness=1, highlightbackground=BORDER)
        footer.grid(row=3, column=0, sticky="ew")
        tk.Label(footer, text="学号已存在时：", bg=WHITE, fg=MUTED,
                 font=(FONT, 9)).pack(side="left")
        ttk.Radiobutton(footer, text="跳过", value="skip", variable=self.overwrite).pack(side="left", padx=(4, 10))
        ttk.Radiobutton(footer, text="覆盖原记录", value="update", variable=self.overwrite).pack(side="left")
        confirm = ttk.Button(footer, text=f"确认导入 {len(self.batch.students)} 条",
                             style="Primary.TButton", command=self._confirm,
                             state="normal" if self.batch.students else "disabled")
        confirm.pack(side="right")
        ttk.Button(footer, text="取消", command=self.destroy).pack(side="right", padx=8)

    # ---------- 行为 ----------

    def _confirm(self):
        try:
            stats = self.service.import_students(self.batch, overwrite=self.overwrite.get() == "update")
        except Exception as error:
            self.handle_error(error)
            return
        self.destroy()
        self.on_done(stats)
