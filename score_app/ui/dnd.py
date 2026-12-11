"""拖拽支持：装了 tkinterdnd2 才能接收文件拖入，没装则只用按钮导入。

app.py 用 ROOT_CLASS 创建主窗口，dashboard 用 DND_FILES 注册拖放目标，
两处都只依赖这里的两个名字，因此缺少依赖时界面照常可用。
"""

import tkinter as tk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    ROOT_CLASS = TkinterDnD.Tk
    ENABLED = True
except Exception:      # 缺少依赖或 tkdnd 二进制加载失败时退化为普通窗口
    DND_FILES = None
    ROOT_CLASS = tk.Tk
    ENABLED = False


def dropped_paths(widget, event_data):
    """把拖放事件里的路径串拆成列表（Windows 上可能是 {C:/a b.xlsx}）。"""
    try:
        return [str(path) for path in widget.tk.splitlist(event_data)]
    except Exception:
        return [str(event_data)]
