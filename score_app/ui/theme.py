"""统一颜色、字体与控件样式。"""

from tkinter import ttk

BG = "#F3F5FA"
WHITE = "#FFFFFF"
TEXT = "#19253D"
MUTED = "#718096"
PRIMARY = "#245BE4"
NAVY = "#152B50"
BORDER = "#E4E9F2"
FONT = "Microsoft YaHei UI"


def setup_theme(root):
    root.configure(background=BG)
    root.option_add("*Font", (FONT, 10))
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=WHITE)
    style.configure("TLabel", background=BG, foreground=TEXT, font=(FONT, 10))
    style.configure("Card.TLabel", background=WHITE)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("CardMuted.TLabel", background=WHITE, foreground=MUTED, font=(FONT, 9))
    style.configure("Title.TLabel", font=(FONT, 21, "bold"))
    style.configure("Section.TLabel", background=WHITE, font=(FONT, 13, "bold"))
    style.configure("Metric.TLabel", background=WHITE, font=(FONT, 24, "bold"))
    style.configure("TEntry", padding=(10, 9), bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER)
    style.map("TEntry", bordercolor=[("focus", PRIMARY)])
    style.configure("Compact.TEntry", padding=(8, 6))
    style.configure("TButton", padding=(13, 9), font=(FONT, 10), background=WHITE,
                    foreground=TEXT, bordercolor=BORDER, focuscolor=WHITE)
    style.map("TButton", background=[("active", "#EAF0FF")])
    style.configure("Primary.TButton", background=PRIMARY, foreground=WHITE,
                    bordercolor=PRIMARY, focuscolor=PRIMARY)
    style.map("Primary.TButton", background=[("active", "#1949C1"), ("disabled", "#A6B9EB")],
              foreground=[("disabled", WHITE)])
    style.configure("Danger.TButton", foreground="#C23E4A", background="#FFF1F2", bordercolor="#FBD5DA")
    style.map("Danger.TButton", background=[("active", "#FFE1E5")], foreground=[("disabled", "#C5A2A7")])
    style.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=TEXT,
                    rowheight=38, borderwidth=0, font=(FONT, 10))
    style.configure("Treeview.Heading", background="#EFF3FA", foreground="#52627B",
                    padding=(8, 12), font=(FONT, 9, "bold"), relief="flat")
    style.map("Treeview", background=[("selected", "#DFE9FF")], foreground=[("selected", "#173D8E")])
    style.map("Treeview.Heading", background=[("active", "#DFE9FF")])
    style.configure("TNotebook", background=WHITE, borderwidth=0, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", background="#EFF3FA", foreground="#52627B",
                    padding=(16, 8), font=(FONT, 9, "bold"), borderwidth=0)
    style.map("TNotebook.Tab", background=[("selected", WHITE)],
              foreground=[("selected", PRIMARY)], expand=[("selected", (0, 0, 0, 1))])
    style.configure("TSeparator", background=BORDER)
    style.configure("Vertical.TScrollbar", background="#CBD5E5", troughcolor=WHITE,
                    bordercolor=WHITE, arrowcolor=MUTED)
    style.configure("Horizontal.TScrollbar", background="#CBD5E5", troughcolor=WHITE,
                    bordercolor=WHITE, arrowcolor=MUTED)
