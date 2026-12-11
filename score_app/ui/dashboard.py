"""成绩管理页面：表单、搜索列表、排序与统计。"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..config import FIELDS
from ..exporters import export_scores
from ..importers import accepts, parse_file
from ..models import ValidationError
from .dnd import DND_FILES, ENABLED as DND_ENABLED, dropped_paths
from .import_dialog import ImportDialog
from .student_info import StudentInfoWindow
from .theme import FONT, NAVY, PRIMARY, WHITE


class Dashboard(ttk.Frame):
    """负责显示数据和处理点击事件，业务操作交给 service。"""

    def __init__(self, parent, service, username, database_label, on_logout, handle_error):
        super().__init__(parent)
        self.service = service
        self.handle_error = handle_error
        self.students = []
        self.selected_no = None
        self.sort_field = "student_no"
        self.sort_reverse = False
        self.search_value = tk.StringVar()
        # StringVar 与 Entry 双向绑定：get() 读取输入，set() 回填表单。
        self.form_values = {field: tk.StringVar() for field, _ in FIELDS}
        self.status = tk.StringVar(value="就绪")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        top = tk.Frame(self, bg=NAVY, padx=24, pady=17)
        top.grid(row=0, column=0, sticky="ew")
        tk.Label(top, text="S", bg=PRIMARY, fg=WHITE, width=3, pady=3,
                 font=(FONT, 15, "bold")).pack(side="left", padx=(0, 13))
        tk.Label(top, text="学生成绩管理系统", bg=NAVY, fg=WHITE,
                 font=(FONT, 14, "bold")).pack(side="left")
        ttk.Button(top, text="退出登录", command=on_logout).pack(side="right")
        tk.Label(top, text=f"教师  /  {username}", bg=NAVY, fg="#CCDAF3",
                 font=(FONT, 10)).pack(side="right", padx=20)

        content = ttk.Frame(self, padding=(24, 20, 24, 12))
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(2, weight=1)
        heading = ttk.Frame(content)
        heading.grid(row=0, column=0, sticky="ew", pady=(0, 18))
        ttk.Label(heading, text="成绩工作台", style="Title.TLabel").pack(side="left")
        ttk.Label(heading, text="清晰记录每一次进步", style="Muted.TLabel").pack(side="left", padx=18, pady=(9, 0))

        metrics = ttk.Frame(content)
        metrics.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        self.metric_values = {}
        for index, (key, title, note, color) in enumerate((
            ("count", "学生人数", "当前查询结果", PRIMARY),
            ("average", "平均总分", "综合测评总分平均值", "#318978"),
            ("highest", "最高总分", "综合测评总分最高值", "#8B5AC7"),
            ("pass_rate", "及格比例", "综合测评总分 ≥ 60", "#C18A2C"),
        )):
            metrics.columnconfigure(index, weight=1, uniform="metrics")
            card = ttk.Frame(metrics, style="Card.TFrame", padding=(18, 13))
            card.grid(row=0, column=index, sticky="nsew", padx=(0, 12) if index < 3 else 0)
            ttk.Label(card, text=title, style="CardMuted.TLabel").pack(anchor="w")
            value = ttk.Label(card, text="—", style="Metric.TLabel", foreground=color)
            value.pack(anchor="w", pady=(3, 2))
            self.metric_values[key] = value
            ttk.Label(card, text=note, style="CardMuted.TLabel").pack(anchor="w")

        workspace = ttk.Frame(content)
        workspace.grid(row=2, column=0, sticky="nsew")
        workspace.columnconfigure(1, weight=1)
        workspace.rowconfigure(0, weight=1)
        self._build_form(workspace)
        self._build_table(workspace)

        footer = ttk.Frame(content)
        footer.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        ttk.Label(footer, textvariable=self.status, style="Muted.TLabel", font=(FONT, 9)).pack(side="left")
        ttk.Label(footer, text=database_label, style="Muted.TLabel", font=(FONT, 9)).pack(side="right")
        self.refresh()
        # 界面建好后再注册拖放，子控件这时才存在。
        self._register_drop_targets(self)

    def _build_form(self, parent):
        wrapper = ttk.Frame(parent, style="Card.TFrame", width=292)
        wrapper.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
        wrapper.grid_propagate(False)
        wrapper.columnconfigure(0, weight=1)
        wrapper.rowconfigure(0, weight=1)
        canvas = tk.Canvas(wrapper, background=WHITE, highlightthickness=0, width=292)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=scrollbar.set)
        form = ttk.Frame(canvas, style="Card.TFrame", padding=18)
        window = canvas.create_window((0, 0), window=form, anchor="nw")
        form.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
        def scroll(event):
            if form.winfo_height() > canvas.winfo_height():
                canvas.yview_scroll(-int(event.delta / 120), "units")
            return "break"
        form.bind("<MouseWheel>", scroll)
        form.columnconfigure(0, weight=1, uniform="form")
        form.columnconfigure(1, weight=1, uniform="form")
        ttk.Label(form, text="学生成绩", style="Section.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        self.form_hint = ttk.Label(form, text="填写资料后，点击新增记录", style="CardMuted.TLabel")
        self.form_hint.grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 16))
        self.entries = {}
        positions = {
            "student_no": (2, 0, 2), "name": (4, 0, 1), "college": (4, 1, 1),
            "course_score": (6, 0, 1), "average_score": (6, 1, 1),
            "teacher_rating": (8, 0, 1), "total_score": (8, 1, 1),
        }
        for field, label in FIELDS:
            row, column, span = positions[field]
            padx = (0, 6) if span == 1 and column == 0 else ((6, 0) if column == 1 else 0)
            ttk.Label(form, text=label, style="Card.TLabel").grid(
                row=row, column=column, columnspan=span, sticky="w", padx=padx,
            )
            entry = ttk.Entry(form, textvariable=self.form_values[field], width=12, style="Compact.TEntry")
            entry.grid(row=row + 1, column=column, columnspan=span, sticky="ew", padx=padx, pady=(5, 10))
            entry.bind("<MouseWheel>", scroll)
            self.entries[field] = entry
        ttk.Label(form, text="各项分数为 0～100，最多保留两位小数。\n总分独立录入，不自动计算权重。",
                  style="CardMuted.TLabel").grid(row=10, column=0, columnspan=2, sticky="w", pady=(0, 14))
        ttk.Button(form, text="＋ 新增记录", style="Primary.TButton", command=self.add).grid(
            row=11, column=0, columnspan=2, sticky="ew", pady=(0, 10),
        )
        self.update_button = ttk.Button(form, text="保存修改", command=self.save_changes, state="disabled")
        self.update_button.grid(row=12, column=0, sticky="ew", padx=(0, 5))
        self.delete_button = ttk.Button(form, text="删除记录", style="Danger.TButton", command=self.delete, state="disabled")
        self.delete_button.grid(row=12, column=1, sticky="ew", padx=(5, 0))
        ttk.Button(form, text="清空表单 / 取消选择", command=self.clear_form).grid(
            row=13, column=0, columnspan=2, sticky="ew", pady=(10, 0),
        )
        form.rowconfigure(14, weight=1)

    def _build_table(self, parent):
        panel = ttk.Frame(parent, style="Card.TFrame", padding=20)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(4, weight=1)
        header = ttk.Frame(panel, style="Card.TFrame")
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="成绩列表", style="Section.TLabel").pack(side="left")
        ttk.Button(header, text="导出当前列表", command=self.export).pack(side="right")
        ttk.Button(header, text="导入 Excel", command=self.choose_file).pack(side="right", padx=(0, 8))
        ttk.Button(header, text="基本信息", command=self.show_info).pack(side="right", padx=(0, 8))

        toolbar = ttk.Frame(panel, style="Card.TFrame")
        toolbar.grid(row=1, column=0, sticky="ew", pady=(17, 10))
        toolbar.columnconfigure(0, weight=1)
        self.search_entry = ttk.Entry(toolbar, textvariable=self.search_value, width=18)
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.search_entry.bind("<Return>", lambda _event: self.refresh())
        ttk.Button(toolbar, text="搜索", style="Primary.TButton", command=self.refresh).grid(row=0, column=1, padx=(0, 8))
        ttk.Button(toolbar, text="重置", command=self.reset_search).grid(row=0, column=2)
        self._build_drop_banner(panel, 2)
        ttk.Label(panel, text="按学号、姓名或院系搜索；点击表头排序，选中记录编辑，双击行查看学生信息。",
                  style="CardMuted.TLabel").grid(row=3, column=0, sticky="w", pady=(0, 14))
        container = ttk.Frame(panel, style="Card.TFrame")
        container.grid(row=4, column=0, sticky="nsew")
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(container, columns=[field for field, _ in FIELDS], show="headings", selectmode="browse")
        for (field, label), width in zip(FIELDS, (100, 80, 160, 95, 100, 95, 120)):
            self.tree.heading(field, text=label, command=lambda key=field: self.sort_by(key))
            self.tree.column(field, width=width, minwidth=width, anchor="w" if field == "college" else "center")
        self.tree.tag_configure("even", background=WHITE)
        self.tree.tag_configure("odd", background="#F7F9FD")
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(container, orient="horizontal", command=self.tree.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.bind("<<TreeviewSelect>>", self.select_student)
        self.tree.bind("<Double-1>", self._on_row_double_click)
        self.empty_label = ttk.Label(container, text="暂无成绩记录\n\n在左侧添加学生，把 Excel 拖进来，或调整搜索条件。",
                                     style="CardMuted.TLabel", justify="center")
        self.count_label = ttk.Label(panel, text="", style="CardMuted.TLabel")
        self.count_label.grid(row=5, column=0, sticky="w", pady=(12, 0))

    # ---------- 表格批量导入：拖放 + 按钮 ----------

    def _build_drop_banner(self, parent, row):
        """常驻提示条；拖入文件时整条会高亮。"""
        self.drop_banner = tk.Frame(parent, bg="#F2F6FF", highlightthickness=1,
                                    highlightbackground="#C9D8FF")
        self.drop_banner.grid(row=row, column=0, sticky="ew", pady=(0, 10))
        self.drop_label = tk.Label(self.drop_banner, anchor="w", padx=12, pady=9,
                                   bg="#F2F6FF", fg="#3C5AA6", font=(FONT, 9))
        self.drop_label.pack(fill="x")
        self._paint_drop_banner(hover=False)

    def _paint_drop_banner(self, hover):
        """hover=True 表示文件正悬停在窗口上。"""
        if hover:
            self.drop_banner.configure(bg="#E3ECFF", highlightbackground=PRIMARY)
            self.drop_label.configure(bg="#E3ECFF", fg=PRIMARY, text="松开鼠标，导入这个文件")
            return
        self.drop_banner.configure(bg="#F2F6FF", highlightbackground="#C9D8FF")
        hint = ("⇩  把 Excel / CSV 文件拖到窗口任意位置即可导入；也可以点「导入 Excel」选择文件"
                if DND_ENABLED else
                "当前环境未启用拖放；请点「导入 Excel」选择文件（安装 tkinterdnd2 后可拖入）")
        self.drop_label.configure(bg="#F2F6FF", fg="#3C5AA6", text=hint)

    def _register_drop_targets(self, widget):
        """递归注册拖放目标，让表格、按钮上也都能接收拖入的文件。"""
        if not DND_ENABLED:
            return
        try:
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_drop)
            widget.dnd_bind("<<DropEnter>>", self._on_drag_enter)
            widget.dnd_bind("<<DropLeave>>", self._on_drag_leave)
        except Exception:
            pass
        for child in widget.winfo_children():
            self._register_drop_targets(child)

    def _on_drag_enter(self, _event=None):
        self._paint_drop_banner(hover=True)
        return "copy"

    def _on_drag_leave(self, _event=None):
        self._paint_drop_banner(hover=False)

    def _on_drop(self, event):
        """拖放回调：取第一个受支持的文件交给 import_file。"""
        self._paint_drop_banner(hover=False)
        paths = dropped_paths(self, event.data)
        target = next((path for path in paths if accepts(path)), None)
        if target is None:
            self.handle_error(ValidationError("只支持 .xlsx / .xlsm / .csv 文件；老式 .xls 请先另存为 .xlsx。"))
            return
        self.import_file(target)
        return getattr(event, "action", "copy")

    def choose_file(self):
        """按钮入口：打开文件选择框。"""
        path = filedialog.askopenfilename(
            parent=self, title="选择要导入的成绩表",
            filetypes=[("Excel / CSV", "*.xlsx *.xlsm *.csv"), ("Excel 工作簿", "*.xlsx *.xlsm"),
                       ("CSV 表格", "*.csv"), ("全部文件", "*.*")],
        )
        if path:
            self.import_file(path)

    def import_file(self, path):
        """解析文件后先弹预览，确认之后才写数据库。"""
        try:
            batch = parse_file(path)
        except Exception as error:
            self.handle_error(error)
            return
        ImportDialog(self, batch, self.service, self.handle_error, self._after_import)

    def _after_import(self, stats):
        """预览窗口确认导入后回到这里：刷新列表并汇报结果。"""
        self.search_value.set("")
        self.refresh()
        parts = [f"新增 {stats['added']} 条"]
        if stats.get("updated"):
            parts.append(f"覆盖 {stats['updated']} 条")
        if stats.get("skipped"):
            parts.append(f"跳过 {stats['skipped']} 条（学号已存在）")
        if stats.get("issues"):
            parts.append(f"未导入 {len(stats['issues'])} 条（数据不合法）")
        summary = "，".join(parts)
        self.status.set("导入完成：" + summary)
        messagebox.showinfo("导入完成", summary + "。", parent=self)

    # ---------- 学生信息系统 ----------

    def _on_row_double_click(self, event):
        """双击数据行打开信息卡；双击表头或空白处不响应。"""
        if self.tree.identify_row(event.y):
            self.show_info()

    def show_info(self):
        selection = self.tree.selection()
        student_no = selection[0] if selection else self.selected_no
        if not student_no:
            messagebox.showinfo("学生信息", "请先在右侧列表点击一名学生，或双击该行。", parent=self)
            return
        StudentInfoWindow(self, self.service, student_no, self.handle_error)

    def _values(self):
        return {field: variable.get() for field, variable in self.form_values.items()}

    def refresh(self, message=None):
        """重新查询数据库、清空编辑状态，再刷新表格和统计卡片。"""
        try:
            students = self.service.search(self.search_value.get())
        except Exception as error:
            self.handle_error(error)
            return
        self.students = students
        self.clear_form()
        self.render()
        self.status.set(message or (f"已查询：{self.search_value.get().strip()}" if self.search_value.get().strip() else "已显示全部成绩"))

    def render(self):
        """把学生对象列表转换为表格中的行，并显示当前排序方向。"""
        if self.sort_field == "student_no":
            # 按数值排序学号，并用原字符串区分 01 与 1。
            key = lambda student: (int(student.student_no), student.student_no)
        else:
            key = lambda student: getattr(student, self.sort_field)
        self.students.sort(key=key, reverse=self.sort_reverse)
        selected = self.selected_no
        children = self.tree.get_children()
        if children:
            self.tree.delete(*children)
        for index, student in enumerate(self.students):
            self.tree.insert("", "end", iid=student.student_no, values=student.display_values(),
                             tags=("even" if index % 2 == 0 else "odd",))
        if selected and self.tree.exists(selected):
            self.tree.selection_set(selected)
            self.tree.see(selected)
        for field, label in FIELDS:
            marker = (" ▼" if self.sort_reverse else " ▲") if field == self.sort_field else ""
            self.tree.heading(field, text=label + marker)
        statistics = self.service.statistics(self.students)
        for name, widget in self.metric_values.items():
            value = statistics[name]
            text = "—" if value is None else (str(value) if name == "count" else f"{value:.1f}" + ("%" if name == "pass_rate" else ""))
            widget.configure(text=text)
        self.count_label.configure(text=f"共 {len(self.students)} 条记录  ·  导出遵循当前筛选与排序")
        if self.students:
            self.empty_label.place_forget()
        else:
            self.empty_label.place(relx=0.5, rely=0.42, anchor="center")

    def sort_by(self, field):
        self.sort_reverse = not self.sort_reverse if self.sort_field == field else field in {key for key, _ in FIELDS[3:]}
        self.sort_field = field
        self.render()
        label = dict(FIELDS)[field]
        self.status.set(f"已按{label}{'降序' if self.sort_reverse else '升序'}排列")

    def select_student(self, _event=None):
        """选中表格行后，将该学生的信息回填到左侧表单。"""
        selection = self.tree.selection()
        if not selection:
            return
        student = next((item for item in self.students if item.student_no == selection[0]), None)
        if student is None:
            return
        self.selected_no = student.student_no
        for (field, _), value in zip(FIELDS, student.display_values()):
            self.form_values[field].set(value)
        self.entries["student_no"].configure(state="readonly")
        self.update_button.configure(state="normal")
        self.delete_button.configure(state="normal")
        self.form_hint.configure(text=f"正在编辑学号 {student.student_no}")

    def clear_form(self):
        self.selected_no = None
        for variable in self.form_values.values():
            variable.set("")
        self.entries["student_no"].configure(state="normal")
        self.update_button.configure(state="disabled")
        self.delete_button.configure(state="disabled")
        self.form_hint.configure(text="填写资料后，点击新增记录")
        if self.tree.selection():
            self.tree.selection_remove(*self.tree.selection())

    def reset_search(self):
        self.search_value.set("")
        self.refresh()

    def add(self):
        """按钮回调：读取表单 → 调用业务层保存 → 刷新列表。"""
        try:
            student = self.service.add(self._values())
        except Exception as error:
            self.handle_error(error)
            return
        self.search_value.set("")
        self.refresh(f"已新增：{student.name}（{student.student_no}），数据已保存")

    def save_changes(self):
        """保存选中学生的修改；避免与 Tkinter 自带的 update() 重名。"""
        try:
            if not self.selected_no:
                raise ValidationError("请先在右侧列表选择一条记录。")
            student = self.service.update(self._values(), self.selected_no)
        except Exception as error:
            self.handle_error(error)
            return
        self.refresh(f"已保存修改：{student.name}（{student.student_no}）")

    def delete(self):
        if not self.selected_no:
            self.handle_error(ValidationError("请先在右侧列表选择一条记录。"))
            return
        student_no = self.selected_no
        name = self.form_values["name"].get()
        if not messagebox.askyesno("确认删除", f"确定删除 {name}（{student_no}）的成绩记录？", parent=self):
            return
        try:
            self.service.delete(student_no)
        except Exception as error:
            self.handle_error(error)
            return
        self.refresh(f"已删除：{name}（{student_no}）")

    def export(self):
        if not self.students:
            messagebox.showinfo("导出成绩", "当前没有可导出的成绩，请先添加记录或调整搜索条件。", parent=self)
            return
        destination = filedialog.asksaveasfilename(
            parent=self, title="导出当前成绩列表", defaultextension=".xlsx",
            initialfile="student_scores.xlsx",
            filetypes=[("Excel 工作簿", "*.xlsx"), ("CSV 表格", "*.csv")],
        )
        if not destination:
            return
        try:
            export_scores(self.students, destination)
        except Exception as error:
            self.handle_error(error)
            return
        self.status.set(f"已导出 {len(self.students)} 条记录")
        messagebox.showinfo("导出成功", f"已保存 {len(self.students)} 条记录：\n{destination}", parent=self)
