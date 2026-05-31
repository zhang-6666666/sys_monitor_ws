# ROS2 System Monitor — SCI-Style Flowcharts

> Suitable for academic papers (SCI/EI). Export as SVG for vector quality.

---

## Fig. 1: System Architecture

```mermaid
%%{init: {'theme': 'neutral', 'themeVariables': {'fontFamily': 'Arial', 'fontSize': '11px'}, 'flowchart': {'curve': 'basis'}}}%%
flowchart LR
    P["Publisher Node<br/><br/>publisher_node<br/>━━━━━━━━━━━<br/>Acquires:<br/>• CPU usage<br/>• Memory usage<br/>• Network I/O"] -->|"publish<br/>1 Hz"| T(("/system_status<br/><br/>Topic<br/>━━━━━<br/>SystemStatus<br/>Message"))
    T -->|"subscribe"| G["GUI Node<br/><br/>gui_node<br/>━━━━━━━━━━━<br/>Displays:<br/>• Timestamp<br/>• Hostname<br/>• All metrics"]
    T -.->|"DDS Discovery<br/>same DOMAIN_ID"| R["Remote GUI Node<br/><br/>gui_node<br/>━━━━━━━━━━━<br/>LAN Host<br/>Same topic"]

    style P fill:#e8e8e8,stroke:#333,stroke-width:1.5px,color:#000
    style T fill:#ffffff,stroke:#333,stroke-width:1.5px,color:#000
    style G fill:#e8e8e8,stroke:#333,stroke-width:1.5px,color:#000
    style R fill:#ffffff,stroke:#666,stroke-width:1px,color:#000,stroke-dasharray:4 4
```

## Fig. 2: Publisher Node Workflow

```mermaid
%%{init: {'theme': 'neutral', 'themeVariables': {'fontFamily': 'Arial', 'fontSize': '10px'}, 'flowchart': {'curve': 'basis'}}}%%
flowchart TD
    S(("Start")) --> I["rclpy.init()"]
    I --> N["Create PublisherNode"]
    N --> T["create_publisher()<br/>topic: /system_status"]
    T --> M["create_timer()<br/>period: 1.0 s"]
    M --> H["Get hostname<br/>Init counters"]
    H --> L["rclpy.spin()"]
    L --> C{"Timer fires<br/>every 1 s?"}
    C -->|"Yes"| M1["msg = SystemStatus()"]
    M1 --> M2["Read: CPU / Memory / Network<br/>via psutil library"]
    M2 --> M3["Compute network rate:<br/>current − previous"]
    M3 --> M4["publisher.publish(msg)"]
    M4 --> L
    C -->|"No"| L
    L -->|"Ctrl+C"| D["destroy_node()<br/>rclpy.shutdown()"]
    D --> E(("End"))

    style S fill:#333,stroke:#333,color:#fff
    style E fill:#333,stroke:#333,color:#fff
    style M4 fill:#ddd,stroke:#333,stroke-width:1.5px,color:#000
    style C fill:#fff,stroke:#333,stroke-width:1px,color:#000
```

## Fig. 3: GUI Node Workflow

```mermaid
%%{init: {'theme': 'neutral', 'themeVariables': {'fontFamily': 'Arial', 'fontSize': '10px'}, 'flowchart': {'curve': 'basis'}}}%%
flowchart TD
    S(("Start")) --> I["rclpy.init()"]
    I --> N["Create GuiNode"]
    N --> S1["create_subscription()<br/>topic: /system_status"]
    S1 --> S2["latest_msg = None"]
    S2 --> T["Start spin thread<br/>(background)"]
    T --> G["Create tkinter window<br/>8-row label grid"]
    G --> R["Set refresh timer<br/>interval: 500 ms"]
    R --> L["tkinter.mainloop()"]
    L --> F{"Refresh timer<br/>fires?"}
    F -->|"Yes"| C1["Read latest_msg"]
    C1 --> C2{"msg is None?"}
    C2 -->|"Yes"| W["Wait for first data"]
    C2 -->|"No"| U["Update 8 labels<br/>with new values"]
    U --> NXT["Schedule next refresh<br/>after(500 ms)"]
    W --> NXT
    NXT --> L
    L -->|"Close window"| D["rclpy.shutdown()"]
    D --> E(("End"))

    style S fill:#333,stroke:#333,color:#fff
    style E fill:#333,stroke:#333,color:#fff
    style U fill:#ddd,stroke:#333,stroke-width:1.5px,color:#000
    style F fill:#fff,stroke:#333,stroke-width:1px,color:#000
```

## Fig. 4: Data Flow Sequence

```mermaid
%%{init: {'theme': 'neutral', 'themeVariables': {'fontFamily': 'Arial', 'fontSize': '10px'}}}%%
sequenceDiagram
    participant OS as Operating System
    participant P as Publisher Node
    participant T as Topic<br/>/system_status
    participant G as GUI Node
    participant W as tkinter Window

    loop Every 1 second
        OS->>P: Timer triggers
        P->>OS: psutil query (CPU, RAM, Net)
        OS-->>P: Return metrics
        P->>P: Assemble SystemStatus msg
        P->>T: publish(message)
        T->>G: Deliver to subscriber
        G->>G: callback(msg)<br/>store in latest_msg
    end

    loop Every 500 ms
        W->>G: Read latest_msg
        G-->>W: Return message
        W->>W: Update display labels
    end
```

---

## Export for SCI Paper

To generate publication-quality figures:

```bash
# 1. Open this file in VS Code
code flowchart_sci.md

# 2. Preview with Ctrl+Shift+V

# 3. Export Mermaid to SVG (using mermaid-cli)
npm install -g @mermaid-js/mermaid-cli
mmdc -i flowchart_sci.md -o figures/ --backgroundColor white -w 1200

# Or: Copy-paste each diagram to https://mermaid.live → download SVG
```

**SCI formatting checklist:**
- ✅ Neutral grayscale theme (print-friendly)
- ✅ Arial font, 8–11 pt (readable at column width)
- ✅ Consistent 1.5 pt stroke, rounded curves
- ✅ Start/End nodes in black, decision nodes in white
- ✅ Vector SVG output — no pixelation at any scale
- ✅ Add figure captions separately in your LaTeX/Word document
