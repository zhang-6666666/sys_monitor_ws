# ROS2 系统状态监控 — 项目架构流程图

## 整体架构

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#4CAF50', 'primaryTextColor': '#fff', 'lineColor': '#666'}}}%%
graph TB
    PUB["📡 publisher_node<br/>数据采集节点"]
    TOPIC{{"📨 话题: /system_status<br/>消息: SystemStatus"}}
    GUI["🖥️ gui_node<br/>GUI 显示节点"]
    REMOTE["🌐 远程 gui_node<br/>局域网其他主机"]

    PUB -->|"每秒发布消息"| TOPIC
    TOPIC -->|"订阅接收"| GUI
    TOPIC -.->|"DDS 自动发现<br/>同一 ROS_DOMAIN_ID"| REMOTE

    style PUB fill:#4CAF50,color:#fff,stroke:#333,stroke-width:2px
    style GUI fill:#2196F3,color:#fff,stroke:#333,stroke-width:2px
    style REMOTE fill:#9C27B0,color:#fff,stroke:#333,stroke-width:2px
    style TOPIC fill:#FF9800,color:#fff,stroke:#333,stroke-width:2px
```

## publisher_node 内部流程

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontSize': '14px'}}}%%
graph TD
    START(("🚀 main 启动"))
    INIT["rclpy.init<br/>初始化 ROS2 客户端"]
    CREATE["📦 创建 PublisherNode"]
    S1["🏷️ 注册节点名<br/>publisher_node"]
    S2["📡 create_publisher<br/>话题: system_status"]
    S3["⏰ create_timer<br/>周期: 1 秒"]
    S4["💻 获取主机名<br/>初始化网络计数器"]
    SPIN["🔄 rclpy.spin<br/>进入事件循环"]
    TIMER{"⏰ 定时器触发?<br/>每秒一次"}
    C1["📝 创建 SystemStatus 消息"]
    C2["🕐 datetime.now()<br/>采集时间戳"]
    C3["📊 psutil.cpu_percent()<br/>采集 CPU 使用率"]
    C4["💾 psutil.virtual_memory()<br/>采集内存数据"]
    C5["🌐 psutil.net_io_counters()<br/>采集网络流量"]
    C6["🔢 差值法计算速率<br/>本次累计 - 上次累计"]
    PUBACT["📤 publish(msg)<br/>发布到系统话题"]
    SHUTDOWN["🛑 destroy + shutdown"]
    END_NODE(("✅ 程序退出"))

    START --> INIT --> CREATE --> S1 --> S2 --> S3 --> S4 --> SPIN
    SPIN --> TIMER
    TIMER --> C1 --> C2 --> C3 --> C4 --> C5 --> C6 --> PUBACT
    PUBACT --> SPIN
    SPIN -->|"Ctrl+C 退出"| SHUTDOWN --> END_NODE

    style START fill:#4CAF50,color:#fff,stroke:#333,stroke-width:2px
    style END_NODE fill:#f44336,color:#fff,stroke:#333,stroke-width:2px
    style PUBACT fill:#FF9800,color:#fff,stroke:#333,stroke-width:2px
    style TIMER fill:#9C27B0,color:#fff,stroke:#333,stroke-width:2px
    style SPIN fill:#607D8B,color:#fff,stroke:#333,stroke-width:2px
```

## gui_node 内部流程

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontSize': '14px'}}}%%
graph TD
    START(("🚀 main 启动"))
    INIT["rclpy.init"]
    G1["🏷️ 注册节点 gui_node"]
    G2["📡 create_subscription<br/>订阅 system_status"]
    G3["📦 latest_msg = None"]
    THREAD["🧵 启动子线程<br/>rclpy.spin 处理 ROS2"]
    GUIMAKE["🪟 创建 SystemMonitorApp<br/>tkinter GUI 窗口"]
    GUI1["📋 8行 Label 网格布局<br/>时间 | 主机 | CPU | 内存 | 网络"]
    GUI2["⏰ root.after(500ms)<br/>设置刷新定时器"]
    MAINLOOP["🔄 tkinter.mainloop()<br/>GUI 主事件循环"]
    REFRESH{"⏰ 刷新触发?<br/>每 500ms"}
    R1["📖 读取 gui_node.latest_msg"]
    R2{"❓ msg is None?"}
    WAIT["⏳ 等待首次数据"]
    R3["✏️ 更新 8 个 Label<br/>config(text=...)"]
    R4["🔁 root.after(500ms)<br/>预约下次刷新"]
    CLOSE["❌ 关闭窗口"]
    SHUTDOWN["🛑 rclpy.shutdown"]
    END_NODE(("✅ 退出"))

    START --> INIT --> G1 --> G2 --> G3 --> THREAD --> GUIMAKE --> GUI1 --> GUI2 --> MAINLOOP
    MAINLOOP --> REFRESH --> R1 --> R2
    R2 -->|"是"| WAIT --> R4
    R2 -->|"否"| R3 --> R4
    R4 --> MAINLOOP
    MAINLOOP -->|"关闭窗口"| CLOSE --> SHUTDOWN --> END_NODE

    style START fill:#4CAF50,color:#fff,stroke:#333,stroke-width:2px
    style END_NODE fill:#f44336,color:#fff,stroke:#333,stroke-width:2px
    style THREAD fill:#9C27B0,color:#fff,stroke:#333,stroke-width:2px
    style R3 fill:#FF9800,color:#fff,stroke:#333,stroke-width:2px
    style MAINLOOP fill:#607D8B,color:#fff,stroke:#333,stroke-width:2px
```

## 消息结构 SystemStatus.msg

```mermaid
%%{init: {'theme': 'base'}}%%
classDiagram
    class SystemStatus {
        +string timestamp     🕐 记录时间
        +string hostname      💻 主机名称
        +float64 cpu_percent  📊 CPU 使用率 %
        +float64 mem_percent  💾 内存使用率 %
        +float64 mem_total    📦 内存总大小 MB
        +float64 mem_free     🆓 剩余内存 MB
        +float64 net_recv     📥 网络接收 MB/s
        +float64 net_sent     📤 网络发送 MB/s
    }
```

## 时序图

```mermaid
%%{init: {'theme': 'base'}}%%
sequenceDiagram
    participant OS as 🖥️ 操作系统
    participant PUB as 📡 publisher_node
    participant TOPIC as 📨 system_status
    participant SUB as 📡 gui_node
    participant GUI as 🪟 tkinter GUI

    loop 每 1 秒
        OS->>PUB: 定时器触发
        PUB->>OS: psutil 查询 CPU/内存/网络
        OS-->>PUB: 返回系统数据
        PUB->>PUB: 组装 SystemStatus 消息
        PUB->>TOPIC: publish(msg)
        TOPIC->>SUB: 推送消息
        SUB->>SUB: callback 存入 latest_msg
    end

    loop 每 500ms
        GUI->>SUB: 读取 latest_msg
        SUB-->>GUI: 返回最新消息
        GUI->>GUI: 更新 8 个 Label
    end
```

## 多线程模型

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontSize': '14px'}}}%%
graph LR
    SPIN["🧵 子线程<br/>rclpy.spin()"]
    CB["📨 callback<br/>收到消息"]
    MSG["📦 共享变量<br/>latest_msg"]
    TK["🪟 主线程<br/>tkinter.mainloop()"]

    SPIN --> CB
    CB -->|"✏️ 写入"| MSG
    MSG -->|"📖 定时读取"| TK

    style SPIN fill:#9C27B0,color:#fff,stroke:#333,stroke-width:2px
    style MSG fill:#FF9800,color:#fff,stroke:#333,stroke-width:2px
    style TK fill:#2196F3,color:#fff,stroke:#333,stroke-width:2px
```
