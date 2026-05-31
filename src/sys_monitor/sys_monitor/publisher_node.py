# ============================================================
# 第1部分：导入依赖库
# ============================================================

# rclpy 是 ROS2 的 Python 客户端库，所有 ROS2 Python 程序都需要它
import rclpy

# Node 是 ROS2 中最核心的基类，我们写的每个节点都要继承它
# 节点 = 一个独立的功能单元，比如"采集数据的节点""显示画面的节点"
from rclpy.node import Node

# SystemStatus 是我们自己定义的消息类型（在 sys_monitor_interfaces 包里）
# 消息 = 节点之间传递的数据结构，类似 C 语言里的 struct
from sys_monitor_interfaces.msg import SystemStatus

# psutil 是 Python 的第三方库，用来读取系统信息（CPU、内存、网络等）
# 安装方法：pip install psutil
import psutil

# socket 是 Python 标准库，这里用来获取本机的主机名
import socket

# datetime 是 Python 标准库，这里用来生成时间戳字符串（年-月-日 时:分:秒）
from datetime import datetime


# ============================================================
# 第2部分：定义发布者节点类
# ============================================================

class PublisherNode(Node):
    """
    系统信息采集节点

    这个节点的工作流程：
    1. 初始化时创建一个"发布者(publisher)"和一个"定时器(timer)"
    2. 定时器每隔 1 秒自动调用一次 timer_callback() 方法
    3. timer_callback() 里采集系统数据，打包成消息，通过发布者发送出去

    类比理解：
    - 节点 = 一个广播站
    - 发布者 = 广播站的发射天线（向特定频率/话题发送）
    - 定时器 = 一个闹钟，每隔一段时间触发一次广播
    - 消息 = 广播的内容
    """

    def __init__(self):
        """
        构造函数：节点创建时自动执行，只执行一次

        这里的 self 代表当前节点实例本身。
        所有以 self. 开头的变量都是"成员变量"，可以在整个类的任何方法中使用。
        """

        # ---- 步骤1：调用父类(Node)的构造函数 ----
        # super() 表示父类（即 Node）
        # 这行代码的意思是：先用父类的规则初始化，再添加我们自己的功能
        # 'publisher_node' 是这个节点的名字，运行 ros2 node list 会看到它
        super().__init__('publisher_node')

        # ---- 步骤2：创建发布者(publisher) ----
        # 发布者的作用：把消息发送到指定的"话题(topic)"上
        #
        # 参数说明：
        #   SystemStatus  - 发布的消息类型（我们自定义的 .msg 文件）
        #   'system_status' - 话题名称，订阅者通过这个名字来找数据
        #                      类比：广播电台的频率，订阅者调到同一频率就能收到
        #   10            - 队列长度（QoS），意思是如果订阅者处理不过来，
        #                      最多缓存 10 条消息，超过就丢弃最旧的
        #
        # 返回类型：create_publisher() 返回一个发布者对象的智能指针(SharedPtr)，
        #          在 Python 里自动管理，我们直接用就行
        self.publisher_ = self.create_publisher(
            SystemStatus,        # 消息类型
            'system_status',     # 话题名称
            10                   # 队列长度
        )

        # ---- 步骤3：创建定时器(timer) ----
        # 定时器的作用：每隔固定时间，自动调用一个回调函数
        #
        # 参数说明：
        #   1.0              - 定时周期（秒），这里设为 1.0 表示每 1 秒触发一次
        #   self.timer_callback - 回调函数名：定时器到期时要执行的函数
        #                         （注意：只写函数名，不加括号，因为不是立即调用）
        self.timer = self.create_timer(1.0, self.timer_callback)

        # ---- 步骤4：获取本机主机名 ----
        # socket.gethostname() 返回本机的计算机名，例如 "hua-REDMI-Book-14"
        # 把它存成成员变量 self.hostname，后续每次发消息时直接用，不需要重复获取
        self.hostname = socket.gethostname()

        # ---- 步骤5：初始化网络流量记录变量 ----
        # psutil 只提供"开机以来的累计收发量"，不是"速率"
        # 我们需要自己计算：本次累计值 - 上次累计值 = 这段时间的流量
        # prev_net_recv / prev_net_sent 用来保存上一次的累计值
        # 初始设为 0.0，表示"还没有上一次的记录"
        self.prev_net_recv = 0.0
        self.prev_net_sent = 0.0

        # ---- 步骤6：打印启动日志 ----
        # get_logger() 获取 ROS2 的日志记录器
        # .info() 输出一条 INFO 级别的日志
        # 运行后终端里会看到：[INFO] [时间戳] [publisher_node]: 系统监控发布者已启动
        self.get_logger().info('系统监控发布者已启动')

    # ============================================================
    # 定时器回调函数：每 1 秒自动调用一次
    # ============================================================
    def timer_callback(self):
        """
        这是本节点最核心的函数，主要做了 3 件事：
        ① 采集系统数据（CPU、内存、网络）
        ② 把数据填入消息对象
        ③ 发布消息
        """

        # ---------- ① 创建一个空的消息对象 ----------
        # SystemStatus() 创建一个空的消息实例，就像 new 了一个 struct
        # 消息的字段定义在 SystemStatus.msg 文件中（共 8 个字段）
        msg = SystemStatus()

        # ---------- ② 填充消息字段 ----------

        # 时间戳：datetime.now() 获取当前时间，strftime() 格式化成字符串
        # 格式 '2026-05-30 20:13:36' 这样人类一眼就能看懂
        msg.timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # 主机名：直接使用初始化时获取并缓存的值
        msg.hostname = self.hostname

        # CPU 使用率（百分比，0~100）
        # psutil.cpu_percent(interval=None) 的含义：
        #   interval=None → 返回自上次调用以来的 CPU 使用率
        #   第一次调用时可能返回 0（因为没有"上次"可比较）
        #   定时器每秒调用一次，所以两次调用间隔约 1 秒，刚好合适
        msg.cpu_percent = psutil.cpu_percent(interval=None)

        # 内存相关数据来自 psutil.virtual_memory()，它返回一个对象，包含：
        #   .percent    → 内存使用率（百分比，0~100）
        #   .total      → 物理内存总大小（字节）
        #   .available  → 可用内存（字节，包括可回收的缓存）
        msg.mem_percent = psutil.virtual_memory().percent

        # / (1024 * 1024) 把字节(Byte)转换成兆字节(MB)
        # 1024 B = 1 KB,  1024 KB = 1 MB
        msg.mem_total = psutil.virtual_memory().total / (1024 * 1024)
        msg.mem_free = psutil.virtual_memory().available / (1024 * 1024)

        # ---- 网络流量：用差值法计算速率 ----
        # psutil.net_io_counters() 返回开机以来的累计网络收发字节数
        #   .bytes_recv → 累计接收字节数
        #   .bytes_sent → 累计发送字节数
        net_io = psutil.net_io_counters()

        # 把累计值从字节转成 MB
        net_recv = net_io.bytes_recv / (1024 * 1024)
        net_sent = net_io.bytes_sent / (1024 * 1024)

        # 关键逻辑：速率 = 本次累计值 - 上次累计值
        # 第一次运行时 prev_net_recv 是 0.0，无法计算差值
        # 所以判断如果 prev_net_recv > 0（说明不是第一次），才计算差值
        if self.prev_net_recv > 0:
            # 本次累计 - 上次累计 = 这 1 秒内的流量（MB/s）
            msg.net_recv = net_recv - self.prev_net_recv
            msg.net_sent = net_sent - self.prev_net_sent
        else:
            # 第一次运行，没有历史数据，流速直接设为 0
            msg.net_recv = 0.0
            msg.net_sent = 0.0

        # 保存本次的累计值，供下一次回调使用
        self.prev_net_recv = net_recv
        self.prev_net_sent = net_sent

        # ---------- ③ 发布消息 ----------
        # 调用发布者的 publish() 方法，把消息发送到 'system_status' 话题上
        # 所有订阅了这个话题的节点都会收到这条消息
        # 类比：按下广播按钮，所有调到这个频率的收音机都能听到
        self.publisher_.publish(msg)


# ============================================================
# 第3部分：主函数 —— 程序的入口
# ============================================================

def main(args=None):
    """
    ROS2 Python 节点的标准启动流程（4 步走）

    这个函数在 setup.py 的 console_scripts 里注册为可执行入口：
        publisher_node = sys_monitor.publisher_node:main
    当你在终端输入 ros2 run sys_monitor publisher_node 时，
    ROS2 就会找到这个 main() 函数并执行它。
    """

    # ---- 步骤1：初始化 rclpy（ROS2 Python 客户端库） ----
    # 这行代码必须在任何 ROS2 操作之前执行
    # 它会解析命令行参数、初始化 DDS（数据分发服务）、设置信号处理等
    # 类比：使用手机前先开机
    rclpy.init(args=args)

    # ---- 步骤2：创建节点实例 ----
    # 执行 PublisherNode() 会触发上面写的 __init__() 构造函数
    # 构造函数里会创建发布者、定时器，一切准备就绪
    # 这一步之后节点开始"活"了，定时器也开始计时
    node = PublisherNode()

    # ---- 步骤3：进入事件循环（spin） ----
    # rclpy.spin(node) 会阻塞在这里，不停地处理这个节点的事件：
    #   - 定时器到期 → 调用 timer_callback()
    #   - 订阅者收到消息 → 调用相应的回调函数
    #   - 服务请求到达 → 调用服务回调
    #
    # 这个循环会一直运行，直到用户按 Ctrl+C 或者节点被关闭
    # 类比：手机开机后进入待机状态，随时响应来电、闹钟等事件
    rclpy.spin(node)

    # ---- 步骤4：清理和关闭 ----
    # 程序退出（Ctrl+C 或正常结束）后执行以下清理：
    # destroy_node() 销毁节点，释放资源
    node.destroy_node()
    # shutdown() 关闭 rclpy 整个客户端库
    rclpy.shutdown()

    # 整个流程总结：
    # init → 创建节点 → spin(循环等事件) → destroy → shutdown
