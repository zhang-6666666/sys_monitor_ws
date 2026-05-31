# ============================================================
# 第1部分：导入依赖库
# ============================================================

# rclpy 是 ROS2 的 Python 客户端库
import rclpy
# Node 是 ROS2 节点的基类，每个节点都要继承它
from rclpy.node import Node
# 导入我们自定义的系统状态消息类型（定义在 SystemStatus.msg 文件中）
from sys_monitor_interfaces.msg import SystemStatus

# tkinter 是 Python 自带的 GUI（图形用户界面）库，不需要额外安装
# 用来画窗口、标签、按钮等界面元素
import tkinter as tk

# Thread 是 Python 标准库，用于创建和管理线程
# 线程 = 让程序同时做多件事，互不阻塞
from threading import Thread


# ============================================================
# 第2部分：ROS2 订阅者节点 —— 负责接收数据
# ============================================================

class GuiNode(Node):
    """
    GUI 显示节点 —— 本质上是一个"订阅者(subscriber)"

    这个节点的工作流程：
    1. 创建一个"订阅者"，监听 'system_status' 话题
    2. 每当发布者发来一条消息，ROS2 自动调用 self.callback()
    3. callback() 把最新的消息存到 self.latest_msg 里
    4. GUI 界面每隔 0.5 秒来取一次 self.latest_msg 并刷新显示

    类比理解：
    - 发布者 = 广播站（不断发送）
    - 订阅者 = 收音机（调到同一频率，收到广播内容）
    - self.latest_msg = 收音机最新收到的广播内容（存下来给 GUI 界面看）
    """

    def __init__(self):
        """
        构造函数：节点创建时自动执行，只执行一次
        """

        # 调用父类(Node)的构造函数，设置节点名称为 'gui_node'
        # 运行 ros2 node list 会看到这个名字
        super().__init__('gui_node')

        # ---- 创建订阅者(subscriber) ----
        # 订阅者的作用：监听某个话题，当话题上有新消息时自动接收
        #
        # 参数说明：
        #   SystemStatus    - 要订阅的消息类型（必须和发布者用的类型一致！）
        #   'system_status' - 要订阅的话题名称（必须和发布者用的话题名称一致！）
        #                      发布者和订阅者通过"话题名称"建立联系，
        #                      就像收音机和广播站通过"频率"匹配一样
        #   self.callback   - 回调函数：收到消息时自动调用这个函数
        #                      注意：只写函数名不加括号，因为不是立即调用
        #   10              - 队列长度，缓存最多 10 条待处理的消息
        #
        # 关键理解：
        #   发布者(topic_ws的publisher_node)  --发布到--> 话题 'system_status'
        #   订阅者(这里的gui_node)          <--订阅---- 话题 'system_status'
        #
        #   两者不需要知道对方的存在，只需要约定好同一个话题名称即可
        #   这就是 ROS2 "话题通信"的核心思想：发布者和订阅者是解耦的
        self.subscription = self.create_subscription(
            SystemStatus,        # 消息类型（必须匹配）
            'system_status',     # 话题名称（必须匹配）
            self.callback,       # 收到消息时调用的函数
            10                   # 队列长度
        )

        # ---- 存储最新接收到的消息 ----
        # 初始值为 None，表示还没有收到任何消息
        # GUI 界面会不断检查这个变量，一旦不是 None 就更新显示
        self.latest_msg = None

        # 打印日志，确认节点启动成功
        self.get_logger().info('GUI 显示节点已启动')

    def callback(self, msg):
        """
        订阅者回调函数 —— 每当话题上有新消息到达，ROS2 自动调用此函数

        参数 msg 就是发布者发来的 SystemStatus 消息，
        包含了时间戳、CPU、内存、网络等所有字段。

        这个函数只做一件简单的事：把收到的消息存到 self.latest_msg 中。
        GUI 界面会在自己的刷新循环里来读取它。

        为什么不在这里直接更新 GUI？
        —— 因为 tkinter 不是线程安全的，ROS2 的回调运行在自己线程里，
           直接在回调中操作 GUI 可能导致崩溃或画面异常。
           所以我们用"存下来，GUI 定时来取"的模式。
        """
        self.latest_msg = msg


# ============================================================
# 第3部分：tkinter GUI 界面类 —— 负责显示数据
# ============================================================

class SystemMonitorApp:
    """
    tkinter 图形界面，负责把系统状态数据展示出来

    设计模式：MVC 的简化版
    - GuiNode（模型/数据层）  →  负责接收 ROS2 消息
    - SystemMonitorApp（视图层） →  负责在屏幕上画出来
    """

    def __init__(self, gui_node: GuiNode):
        """
        初始化 GUI 窗口

        参数 gui_node 是上面创建的 ROS2 节点对象，
        GUI 通过 gui_node.latest_msg 来获取最新数据
        """

        # 保存 ROS2 节点的引用，后面 refresh() 里要用
        self.node = gui_node

        # ---- 创建主窗口 ----
        # tk.Tk() 创建一个顶层窗口，这是所有 GUI 组件的"容器"
        self.root = tk.Tk()
        # 设置窗口标题栏文字
        self.root.title('系统状态监控')
        # 设置窗口大小：宽 420 像素，高 360 像素
        self.root.geometry('420x360')
        # 禁止用户拖拽改变窗口大小（False=宽度不可调, False=高度不可调）
        self.root.resizable(False, False)

        # ---- 标题标签 ----
        # Label = 标签，用来显示一段文字
        # font=('Arial', 16, 'bold') → 字体: Arial, 大小: 16, 加粗
        # .pack(pady=10) → 放置到窗口里，上下各留 10 像素间距
        tk.Label(self.root, text='系统实时状态',
                 font=('Arial', 16, 'bold')).pack(pady=10)

        # ---- 创建数据展示区域的容器 ----
        # Frame = 框架/容器，用来把一组组件组织在一起
        self.frame = tk.Frame(self.root)
        self.frame.pack(pady=10)

        # ---- 用循环创建 8 行数据标签 ----
        # 每行 3 列：[名称标签] [数值标签] [单位标签]
        # 例如:  CPU 使用率:   22.3    %
        #
        # self.labels 是一个字典，key 是字段名，value 是对应的 Label 对象
        # 后面刷新时通过 self.labels['cpu_percent'].config(text='22.3') 来更新数值
        self.labels = {}

        # rows 定义了每一行的内容
        # 每个元素：(显示名称, 消息字段名, [可选的单位])
        rows = [
            ('记录时间:', 'timestamp'),
            ('主机名称:', 'hostname'),
            ('CPU 使用率:', 'cpu_percent', '%'),
            ('内存使用率:', 'mem_percent', '%'),
            ('内存总大小:', 'mem_total', 'MB'),
            ('剩余内存:', 'mem_free', 'MB'),
            ('网络接收:', 'net_recv', 'MB/s'),
            ('网络发送:', 'net_sent', 'MB/s'),
        ]

        # enumerate(rows) 同时给出索引 i（第几行）和 row（该行数据）
        for i, row in enumerate(rows):
            name = row[1]                               # 消息字段名，如 'cpu_percent'
            unit = row[2] if len(row) > 2 else ''       # 单位，如果有的话，如 '%'

            # 第1列：名称标签（如 "CPU 使用率:"）
            # anchor='e'  → 文字右对齐
            # width=14    → 标签宽度为 14 个字符
            # .grid(...)  → 用网格布局放置组件（比 pack 更精确）
            #   row=i, column=0 → 放在第 i 行、第 0 列
            #   sticky='e' → 组件靠右对齐
            tk.Label(self.frame, text=row[0], font=('Arial', 11),
                     anchor='e', width=14).grid(row=i, column=0, sticky='e', pady=2)

            # 第2列：数值标签（如 "22.3"）
            # 初始显示 '--'，等收到数据后再更新
            # fg='#333' → 前景色（字体颜色）设为深灰色
            value_label = tk.Label(
                self.frame, text='--', font=('Arial', 11, 'bold'),
                anchor='w', fg='#333')
            value_label.grid(row=i, column=1, sticky='w', pady=2, padx=5)

            # 把这个标签对象存到字典里，key 是字段名
            # 这样后面可以用 self.labels['cpu_percent'].config(text='22.3') 来更新
            self.labels[name] = value_label

            # 第3列：单位标签（如 "%"、"MB"）
            # 用浅灰色显示，视觉上不抢眼
            if unit:
                tk.Label(self.frame, text=unit,
                         font=('Arial', 10), fg='#666').grid(
                    row=i, column=2, sticky='w')

        # ---- 设置定时刷新 ----
        # 界面需要不断更新显示最新数据，用 after() 实现定时刷新
        # 500 毫秒 = 0.5 秒刷新一次（发布者是每秒发一次，0.5秒刷新够用了）
        self.refresh_interval = 500

        # root.after(延迟毫秒, 要调用的函数)
        # 含义：500 毫秒后调用 self.refresh() 一次
        self.root.after(self.refresh_interval, self.refresh)

        # ---- 设置关闭窗口时的处理函数 ----
        # 当用户点击窗口右上角的 X 按钮时，调用 self.on_close()
        # 'WM_DELETE_WINDOW' 是窗口管理器的"关闭窗口"协议
        self.root.protocol('WM_DELETE_WINDOW', self.on_close)

    # ============================================================
    # GUI 刷新函数：每隔 500ms 调用一次，更新所有显示
    # ============================================================
    def refresh(self):
        """
        从 ROS2 节点取最新消息，更新界面上的所有数值标签

        这个函数的工作流程：
        1. 从 self.node.latest_msg 读取最新消息
        2. 如果有新消息（不是 None），就把每个字段更新到对应的 Label 上
        3. 调用 self.root.after() 预约 500ms 后再执行一次自己
           → 形成一个无限循环的定时刷新
        """

        # 从 ROS2 节点获取最新消息
        msg = self.node.latest_msg

        if msg is not None:   # 已经收到至少一条消息了
            # 更新每个 Label 的显示文字
            # .config(text='...') 修改标签显示的内容

            # 时间戳和主机名是字符串，直接显示
            self.labels['timestamp'].config(text=msg.timestamp)
            self.labels['hostname'].config(text=msg.hostname)

            # f'{msg.cpu_percent:.1f}' 是 Python 的 f-string 格式化
            # :.1f 表示保留 1 位小数，例如 22.333... → '22.3'
            self.labels['cpu_percent'].config(
                text=f'{msg.cpu_percent:.1f}')
            self.labels['mem_percent'].config(
                text=f'{msg.mem_percent:.1f}')

            # :.0f 表示保留 0 位小数（取整），例如 15714.47 → '15714'
            self.labels['mem_total'].config(
                text=f'{msg.mem_total:.0f}')
            self.labels['mem_free'].config(
                text=f'{msg.mem_free:.0f}')

            # :.2f 表示保留 2 位小数，网络流量比较小，2 位小数更合适
            self.labels['net_recv'].config(
                text=f'{msg.net_recv:.2f}')
            self.labels['net_sent'].config(
                text=f'{msg.net_sent:.2f}')

        # 预约下一次刷新：500ms 后再调用 self.refresh
        # 这样就形成了一个永不停止的刷新循环
        # 类比：闹钟响了，做完事后设置 500ms 后的下一个闹钟
        self.root.after(self.refresh_interval, self.refresh)

    # ============================================================
    # 关闭窗口时的处理
    # ============================================================
    def on_close(self):
        """
        用户点击窗口 X 按钮时调用

        root.destroy() 销毁主窗口，结束 mainloop() 循环
        mainloop() 结束后，程序继续往下执行到 rclpy.shutdown()
        """
        self.root.destroy()

    # ============================================================
    # 启动 GUI 主循环
    # ============================================================
    def run(self):
        """
        启动 tkinter 的事件循环（主循环）

        mainloop() 是一个死循环，会一直运行直到窗口被关闭。
        它负责处理所有 GUI 事件：鼠标点击、键盘输入、窗口重绘等。

        类比：mainloop() 就像餐厅的服务员，不断巡视，随时响应客人（事件）的需求。
        """
        self.root.mainloop()


# ============================================================
# 第4部分：主函数 —— 程序的入口
# ============================================================

def main(args=None):
    """
    启动 GUI 监控程序的完整流程

    这里有个特殊的设计：ROS2 和 tkinter 都需要自己的"事件循环"
    - rclpy.spin() 处理 ROS2 事件（消息到达、定时器触发等）
    - root.mainloop() 处理 GUI 事件（画面刷新、鼠标点击等）

    问题：两个都是"死循环"，不能放在同一个线程里串行执行！
    如果先 spin()，GUI 就永远启动不了；
    如果先 mainloop()，ROS2 就永远收不到消息。

    解决方案：多线程
    - 主线程：运行 tkinter 的 mainloop()（GUI 界面）
    - 子线程：运行 rclpy.spin()（ROS2 消息处理）
    两个线程并行运行，互不阻塞。
    """

    # ---- 步骤1：初始化 ROS2 ----
    rclpy.init(args=args)

    # ---- 步骤2：创建 GUI 节点（订阅者） ----
    gui_node = GuiNode()

    # ---- 步骤3：在子线程中运行 ROS2 事件循环 ----
    # Thread 参数说明：
    #   target=rclpy.spin  → 要在线程中执行的函数
    #   args=(gui_node,)   → 传给 spin() 的参数（即我们的节点）
    #                         注意：逗号不能省，(gui_node,) 才是元组
    #   daemon=True        → 设为守护线程，主线程退出时自动结束
    #
    # 理解 daemon=True：
    #   如果用户关闭 GUI 窗口，主线程的 mainloop() 结束
    #   守护线程会自动被终止，不需要手动管理
    spin_thread = Thread(target=rclpy.spin, args=(gui_node,), daemon=True)
    spin_thread.start()  # 启动线程，开始并行执行 rclpy.spin()

    # ---- 步骤4：在主线程中运行 GUI ----
    # 创建 GUI 界面对象，传入 ROS2 节点的引用
    app = SystemMonitorApp(gui_node)
    # run() 调用 mainloop()，程序阻塞在这里直到窗口关闭
    app.run()

    # ---- 步骤5：清理 ----
    # 窗口关闭后，mainloop() 结束，执行到这里
    # shutdown() 关闭整个 rclpy 客户端库
    # 守护线程也会随之结束
    rclpy.shutdown()


# ============================================================
# 整体架构总结
# ============================================================
#
#   [publisher_node.py]                    [gui_node.py]
#   ┌──────────────────┐                  ┌──────────────────────┐
#   │ 定时器(每秒触发)  │                  │                      │
#   │   ↓              │   发布到话题     │  create_subscription │
#   │ 采集系统数据      │ ──────────────→ │   ↓                  │
#   │   ↓              │  system_status  │ callback(存msg)      │
#   │ publish(msg)     │                  │   ↓                  │
#   └──────────────────┘                  │ SystemMonitorApp     │
#                                          │   ↓ (500ms刷新)      │
#                                          │ GUI 窗口显示数据     │
#                                          └──────────────────────┘
#
#   关键概念：
#   1. 话题(topic) = 数据的通道，发布者往里写，订阅者从里读
#   2. 消息(msg)   = 数据的格式，定义了有哪些字段、什么类型
#   3. 节点(node)  = 功能单元，发布者和订阅者是两个独立的节点
#   4. 发布者和订阅者通过"话题名称"匹配，不需要知道对方存在
#   5. 局域网其他主机上运行 gui_node，ROS2 自动发现同一话题，
#      实现跨主机的数据展示
