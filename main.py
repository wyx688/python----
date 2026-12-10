"""程序入口。运行：python main.py"""

import logging

from score_app.config import DATA_DIR, database_options
from score_app.database import Database


def main():
    # 1. 创建数据目录，设置错误日志。
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=DATA_DIR / "app.log", encoding="utf-8", level=logging.ERROR,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    try:
        from score_app.app import ScoreApplication
    except ImportError as error:
        print(f"无法加载图形界面：{error}\n请安装带有 Tcl/Tk 的 Python 3.10 或更高版本。")
        return 1

    try:
        # 2. 创建数据库对象并建表，已有记录不会被覆盖。
        database = Database(**database_options())
        database.initialize()
    except Exception:
        logging.exception("初始化数据库失败")
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "启动失败", "数据库初始化失败。请检查数据库配置和目录权限。\nMySQL 模式请确认已创建 school 数据库并安装 PyMySQL。\n详细信息见 data/app.log。", parent=root,
        )
        root.destroy()
        return 1

    # 3. 创建主窗口，进入事件循环，等待用户点击按钮。
    app = ScoreApplication(database)
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
