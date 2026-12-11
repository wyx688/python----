# 学生成绩管理系统

Python 3.10+ / Tkinter / SQLite，支持可选 MySQL。包含教师注册登录、成绩增删改查、搜索排序、统计、Excel/CSV 导出，以及在窗口里直接拖入 Excel/CSV 批量导入、双击学生查看“学生信息系统”详情页。

## 运行

双击 `start.bat` 即可启动。脚本会在项目目录查找 Python；也可以在 PyCharm 中选择电脑上现有的 Python 解释器运行 `main.py`，或在项目目录执行：

```powershell
python main.py
```

若缺少 Excel 导出或 MySQL 依赖，执行：

```powershell
python -m pip install -r requirements.txt
```

`tkinterdnd2` 只在想用“把文件拖进窗口”这一种导入方式时才需要，没装也能用「导入 Excel」按钮；程序启动时自动探测，缺了就把拖放功能关掉。

Python 需包含 Tkinter。默认使用 `data/student_scores.db`，无需配置 MySQL。本次保留原数据库及教师账号；没有预设公开账号，老师也可自行注册，密码至少 6 位。成绩表当前为空，可手动添加演示记录。

## 文件结构

```text
main.py                    程序入口
start.bat                  Windows 双击启动
requirements.txt           第三方依赖
README.md                  运行说明与代码讲解
data/student_scores.db     原有本地数据库
score_app/
    __init__.py            Python 包标记
    config.py              路径、字段、数据库配置
    models.py              Student 模型与输入校验
    database.py            数据库连接、建表、事务
    repositories.py        SQL 与增删改查
    services.py            注册登录、成绩业务、统计
    exporters.py           Excel/CSV 导出
    importers.py           Excel/CSV 解析、表头识别、逐行校验
    app.py                 主窗口、模块组装、页面切换
    ui/
        __init__.py        界面子包标记
        theme.py           配色、字体、控件样式
        dnd.py             拖放能力探测与文件路径解析
        auth_view.py       注册、登录页面
        dashboard.py       成绩管理页面
        import_dialog.py   导入预览、问题行、跳过/覆盖
        student_info.py    学生信息系统（详情窗口）
```

`screenshots/` 里是界面截图（主界面、导入预览、问题行、学生信息系统），可用于作业文档。不附带 Python 运行环境、测试目录和原始资料副本。`start.bat` 只是方便 Windows 双击启动的简短脚本；模块划分仍保留，避免将数据库、验证和界面挤进同一个大文件。

运行后出现的 `__pycache__` 是 Python 自动缓存，`data/app.log` 是错误日志，可不随作业提交。不要删除 `student_scores.db`，否则会丢失本地账号和成绩。

## 1. main.py：从哪里开始运行

```python
database = Database(**database_options())
database.initialize()
app = ScoreApplication(database)
app.mainloop()
```

`database_options()` 返回配置字典，`**` 将字典展开为关键字参数。`initialize()` 创建缺失的表，不覆盖已有记录。把数据库对象传给主窗口后，`mainloop()` 开始监听点击、输入和窗口事件。

末尾 `if __name__ == "__main__"` 表示直接运行此文件时才启动程序；其他文件导入它时不会自动弹出窗口。

## 2. app.py：连接模块、切换页面

`ScoreApplication` 继承 `tk.Tk`，代表唯一的主窗口。

```python
self.auth_service = AuthService(TeacherRepository(database))
self.score_service = ScoreService(StudentRepository(database))
```

先创建数据访问对象，再交给业务对象。界面只需要调用业务对象，不用自己写 SQL。

`show_auth()` 显示登录页，`submit_auth()` 接收注册或登录数据，登录成功后创建 `Dashboard`。`_replace_page()` 销毁旧页面并显示新页面，因此整个程序只需要一个主窗口和一个主事件循环。

`handle_error()` 将输入错误显示为提示，其他错误写入日志。

## 3. models.py：学生数据和输入校验

`Student` 用 `@dataclass(frozen=True)` 表示一条学生成绩，包含学号、姓名、院系和四项分数。`dataclass` 自动生成初始化等常用方法，`frozen=True` 表示创建后不能直接修改属性；更新成绩时会创建新对象。

`Student.from_form(values)` 接收表单字典，将分数从字符串转换为 `float`，检查学号格式、姓名和院系是否为空、分数是否为有限数字且在 0～100 之间，并保留两位小数。发现问题时用 `raise ValidationError(...)` 通知调用者。

`@classmethod` 允许通过类调用方法，`cls` 就是当前类。`from_row()` 把数据库记录转成学生对象；`as_tuple()` 提供写入数据库的数据；`display_values()` 提供表格显示用的两位小数文本。

## 4. services.py：处理业务规则

`AuthService` 负责注册登录：检查账号、密码、确认密码和重复账号。新密码通过带随机盐的哈希保存，不直接保存明文。登录时使用已保存的盐重新计算哈希并比较。旧 MySQL 账号首次成功登录时会建立新版哈希记录。

`ScoreService` 负责成绩业务。例如：

```python
def add(self, values):
    student = Student.from_form(values)
    self.repository.add(student)
    return student
```

先校验，再保存，最后把结果返回界面。`update()` 要求修改时保持学号不变。`statistics()` 统计当前列表的人数、平均总分、最高总分和及格比例。

及格线为 60；总分独立录入，因为原项目未给出权重公式。`@staticmethod` 表示统计方法不使用对象自身的状态，所以没有 `self` 参数。

## 5. repositories.py：集中编写 SQL

`StudentRepository` 包含 `search()`、`find()`、`add()`、`update()`、`delete()`。新增前通过 `find()` 检查重复，数据库主键约束也能防止重复学号。

```python
self.database.execute(
    "DELETE FROM student_sore WHERE stuno = ?", (student_no,)
)
```

这里使用占位符和独立参数，不将用户输入拼进 SQL。`(student_no,)` 是单元素元组，逗号不能省略。`search()` 支持按学号、姓名、院系模糊查询，并把查询到的记录转换成 `Student` 对象。

`TeacherRepository` 管理教师账户。`student_sore`、`teacher_login` 沿用原项目表名，`app_teacher_credentials` 保存新版账户哈希，兼容原 MySQL 的短密码列。

## 6. database.py：连接和事务

`Database.connect()` 使用 `@contextmanager`，因此可以写：

```python
with self.connect() as connection:
    # 在这里执行数据库操作
```

`yield connection` 把连接交给 `with` 里的代码。成功时 `commit()` 提交；发生异常时 `rollback()` 回滚；最后在 `finally` 中关闭连接。

`execute()` 统一执行 SQL：`fetch=True` 时返回记录，否则返回受影响行数。SQLite 使用 `?` 占位符，MySQL 模式转换为 `%s`。`initialize()` 使用 `CREATE TABLE IF NOT EXISTS` 创建缺失的表。

## 7. ui/：显示界面、响应事件

`theme.py` 集中定义颜色、字体、按钮和表格样式。`auth_view.py` 在同一表单中切换注册／登录模式，并通过回调将输入交给主窗口。

`dashboard.py` 创建统计卡片、左侧表单和右侧表格。`StringVar` 与输入框绑定，`get()` 读取输入，`set()` 回填内容。统一的 `FIELDS` 字段定义配合循环创建表单与表头，避免重复写七份相似代码。

按钮用 `command=self.add` 绑定方法，注意不写括号：把方法交给按钮，点击时才执行。表格用 `bind("<<TreeviewSelect>>", ...)` 监听选择事件，选中后 `select_student()` 回填表单。

表头的 `lambda key=field: self.sort_by(key)` 是简短回调，默认参数保存每个表头自己的字段名。`refresh()` 重新查询数据库，`render()` 排序并更新表格和统计，`save_changes()` 保存修改。保存修改的方法避免使用 `update()`，以免与 Tkinter 自带的方法重名。

`grid()`、`pack()` 是布局管理器，本项目在不同容器中分别使用；`rowconfigure()`、`columnconfigure()` 控制伸缩比例，使表格能跟随窗口变大。

## 8. exporters.py：导出文件

CSV 使用标准库 `csv`，采用 `utf-8-sig` 编码方便识别中文。Excel 使用 `openpyxl`，设置表头颜色、列宽、两位小数、冻结窗格和筛选表格。导出遵循当前筛选和排序，Excel 学号按文本保存，可保留前导 0。CSV 直接用 Excel 打开时可能自动转换学号，需保留前导 0 时优先使用 Excel 格式。

## 9. importers.py：把表格文件变成 Student

`parse_file(path)` 用 `openpyxl`（xlsx/xlsm，`read_only=True`）或标准库 `csv`（csv）把文件读成二维表，先在前 20 行里找“同时含学号和姓名”的那一行当表头，再按别名映射列：学号／学籍号／编号、姓名／名字、院系／学院／系别、课程成绩、考试平均分、教师评分、综合测评总分。缺列按 0 分，越界分数（负分或大于 100）、文件内重复学号会变成 `RowIssue(row, message)` 记进“问题行”，不会中断整次导入。

一次性导入的 `ImportBatch` 只负责“文件里有什么”，不碰数据库；怎么写进库仍由业务层的 `ScoreService.import_students(batch, overwrite=...)` 决定，因此解析和入库可以分别测试。

## 10. ui/dnd.py 与 ui/import_dialog.py：拖进来、先看一眼

`dnd.py` 在导入时探测 `tkinterdnd2`：装了就返回 `TkinterDnD.Tk` 作为根窗口类，并把拖放事件里的文件路径解析成列表；没装就把 `ENABLED` 设为 False，界面自动隐藏拖放提示。`dashboard.py` 递归给整页控件注册拖放目标，所以拖到表格、空白处、输入框都能触发。

拖入或点「导入 Excel」后先弹出 `ImportDialog`：上半部是数据预览（学号、姓名、院系、三项分、总分），第二个页签是问题行，底部可选“学号已存在时跳过或覆盖原记录”，确认后才真正写库，写完由主窗口统一刷新并汇报“新增几条、跳过几条、几条不合法”。

## 11. ui/student_info.py：学生信息系统

双击表格任意一行（或选中后点「基本信息」）会打开独立窗口：顶部是姓名首字做的头像和学号院系，下面依次是基本信息、成绩构成（三项分数条形图）、综合评价（大号总分、等级徽章、班级排名和与平均分的差距）。`step(±1)` 按综合测评总分排名前后翻页；`_fit()` 按内容高度定窗口大小，避免小屏裁掉最后一张卡片。

## 用一次新增操作串起来

```text
点击“新增记录”
  → dashboard.py / add() 读取表单
  → services.py / ScoreService.add() 处理新增业务
  → models.py / Student.from_form() 校验并创建学生对象
  → repositories.py / StudentRepository.add() 检查重复、执行 SQL
  → database.py / execute() 连接、写入、提交、关闭
  → dashboard.py / refresh() 重新查询、更新界面
```

向老师讲解时可以这样表述：本系统把界面、业务逻辑和数据访问分开，使用 Student 模型统一组织数据。界面通过业务层调用数据库，输入先校验，SQL 使用参数化查询，写操作通过事务提交。这样修改界面样式或业务规则时，相关代码更容易定位。

## 可选：连接原 MySQL

默认 SQLite 足够演示。课程要求 MySQL 时，在运行程序的同一 PowerShell 设置：

```powershell
$env:SCORE_DB_BACKEND = 'mysql'
$env:SCORE_DB_HOST = '127.0.0.1'
$env:SCORE_DB_USER = 'root'
$env:SCORE_DB_PASSWORD = '实际密码'
$env:SCORE_DB_NAME = 'school'
python main.py
```

`school` 数据库须已存在，程序只创建缺失的表，不自动迁移本地数据。切回本地可设置 `$env:SCORE_DB_BACKEND = 'sqlite'`。原 `stuno` 列如为整数，仍受原表类型限制。所有教师共享同一份成绩列表。
