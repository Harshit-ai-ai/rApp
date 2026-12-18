flowchart TB
    SMO["SMO / Non-RT RIC framework"]
    subgraph RAP["rApp"]
        CFG["Input configuration"] --> APP["app"]
        APP -->|"Share managedElements and settings"| MGR["rapp_mgr"]
        APP -->|"Create worker_count threads and pass settings"| W["Worker pool"]
        MGR -->|"Owns"| REG[("subscription_registry")]
        MGR -->|"Create or cancel data jobs"| CLIENT["R1 client"]
        RX["r1_adapter"] -->|"Resolve callback key"| MGR
        RX -->|"Enqueue identified report or config event"| Q[("Worker queue")]
        Q -->|"Claim eligible report"| W
        W --> DP["Data processor"]
        DP -->|"Store-only route: persist record"| DB[("networkDB / cellDB")]
        DP -->|"Optimization route: prepared input"| MOD["model"]
        MOD -->|"Use configured engine"| RULE["Predefined algorithm"]
        MOD -->|"Use configured engine"| AI["AI inference engine"]
        RULE -->|"Recommendation"| ACT["actuator"]
        AI -->|"Recommendation"| ACT
        ACT -->|"1. Consume queued config changes for target"| Q
        ACT -->|"2. Refresh target state and revalidate"| DB
        ACT -->|"3. Write only if still applicable"| CLIENT
    end
    CLIENT <-->|"R1 requests and replies"| SMO
    SMO -->|"Subscribed callbacks"| RX
    classDef blue fill:#102440,stroke:#60a5fa,color:#dbeafe
    class CFG,APP,MGR,REG,CLIENT,RX,Q,W,DP,DB,MOD,RULE,AI,ACT,SMO blue
    style RAP fill:#0b1628,stroke:#60a5fa,color:#dbeafe
