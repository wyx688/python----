"""组装依赖、管理页面切换与统一错误提示。"""

import logging
from tkinter import messagebox

from .config import APP_TITLE
from .models import ValidationError
from .repositories import StudentRepository, TeacherRepository
from .services import AuthService, ScoreService
from .ui.auth_view import AuthView
from .ui.dashboard import Dashboard
from .ui.dnd import ROOT_CLASS
from .ui.theme import setup_theme


class ScoreApplication(ROOT_CLASS):
    """主窗口负责连接各模块，在登录页与成绩页之间切换。

    基类由 ui/dnd.py 决定：装了 tkinterdnd2 就继承 TkinterDnD.Tk，
    这样成绩页才能接收从资源管理器拖进来的 Excel 文件。
    """

    def __init__(self, database):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1320x880")
        self.minsize(1100, 800)
        setup_theme(self)
        # Repository 处理 SQL，Service 处理业务，界面只调用 Service。
        self.auth_service = AuthService(TeacherRepository(database))
        self.score_service = ScoreService(StudentRepository(database))
        self.database_label = "本地数据 · 自动保存" if database.backend == "sqlite" else "MySQL 数据 · 自动保存"
        self.page = None
        self.show_auth()

    def _replace_page(self, page_type, *args):
        """销毁旧页面，在同一个主窗口中创建新页面。"""
        if self.page is not None:
            self.page.destroy()
        self.page = page_type(self, *args)
        self.page.pack(fill="both", expand=True)

    def show_auth(self):
        self._replace_page(AuthView, self.submit_auth, self.database_label)

    def submit_auth(self, register, username, password, confirmation):
        """处理登录页提交的数据；登录成功后进入成绩页。"""
        try:
            if register:
                username = self.auth_service.register(username, password, confirmation)
                self.page.toggle_mode()
                self.page.username.set(username)
                self.page.password_entry.focus_set()
                messagebox.showinfo("注册成功", "教师账号已创建，请使用刚设置的密码登录。", parent=self)
                return
            username = self.auth_service.login(username, password)
        except Exception as error:
            self.handle_error(error)
            return
        self._replace_page(Dashboard, self.score_service, username, self.database_label, self.logout, self.handle_error)

    def logout(self):
        if messagebox.askyesno("退出登录", "确定退出当前账号？已提交的成绩均已自动保存。", parent=self):
            self.show_auth()

    def handle_error(self, error):
        if isinstance(error, ValidationError):
            messagebox.showwarning("请检查输入", str(error), parent=self)
        elif isinstance(error, (RuntimeError, PermissionError, ValueError)):
            messagebox.showerror("操作未完成", str(error), parent=self)
        else:
            logging.exception("操作失败", exc_info=(type(error), error, error.__traceback__))
            messagebox.showerror(
                "操作未完成", "操作未能完成，请检查数据库连接，或确认导出文件未被占用。\n详细信息见 data/app.log。", parent=self,
            )

    def report_callback_exception(self, exc_type, exc_value, traceback):
        self.handle_error(exc_value)
