flowchart TB
    SMO["SMO / Non-RT RIC framework"]

    subgraph RAP["rApp"]

        CFG["Input configuration"] --> APP["app"]

        APP -->|"Share managedElements and settings"| MGR["rapp_mgr"]
        APP -->|"Create worker_count threads and pass settings"| W["Worker pool"]
        APP -->|"Configure monitoring duration and thresholds"| MON["Monitoring Engine"]

        MGR -->|"Owns"| REG[("subscription_registry")]

        MGR -->|"Create PM subscription"| CLIENT["R1 client"]
        MGR -->|"Create FM subscription"| CLIENT
        MGR -->|"Create CM subscription"| CLIENT
        MGR -->|"Cancel subscriptions"| CLIENT

        RX["r1_adapter"] -->|"Resolve callback key"| MGR
        RX -->|"Enqueue identified report or config event"| Q[("Worker queue")]

        Q -->|"Claim eligible report"| W

        W --> DP["Data processor"]

        DP -->|"Performance measurements"| PM["PM Data Processor"]
        DP -->|"Fault notifications"| FM["FM Data Processor"]
        DP -->|"Configuration updates"| CM["CM Data Processor"]

        PM -->|"Store counters and calculated KPIs"| DB[("networkDB / cellDB")]
        FM -->|"Store and update alarms"| DB
        CM -->|"Update current configuration"| DB

        DP -->|"Store-only route: persist record"| DB

        DP -->|"Optimization route: prepared input"| REF["Refresh target configuration"]

        Q -->|"Consume pending CM updates for target"| REF
        DB -->|"Read latest configuration"| REF

        REF -->|"Prepared input and latest configuration"| MOD["model / rappEngine"]

        MOD -->|"Use configured engine"| RULE["Predefined algorithm"]
        MOD -->|"Use configured engine"| AI["AI inference engine"]

        RULE -->|"Recommendation"| ACT["actuator"]
        AI -->|"Recommendation"| ACT

        ACT -->|"1. Consume queued config changes for target"| Q
        ACT -->|"2. Refresh target state and revalidate"| DB

        ACT -->|"3. Save previous configuration and baseline KPIs"| HIST[("Configuration change history")]

        HIST -->|"Persist change record"| DB

        ACT -->|"4. Write only if still applicable"| CLIENT

        ACT -->|"5. Start monitoring after confirmed optimization change"| MON

        MON -->|"Create monitoring window for target"| MW["Monitoring Window"]

        APP -->|"Schedule deadline checks"| MON

        PM -->|"Performance KPIs"| MON
        FM -->|"Active and cleared alarms"| MON
        CM -->|"Configuration revision updates"| MON

        DB -->|"Baseline KPIs and current cell state"| MON

        MON -->|"Track duration and sample count"| MW

        MON -->|"Successful monitoring: retain configuration"| DB

        MON -->|"Insufficient samples: flag for review"| DB

        MON -->|"External configuration change: stop old watch"| DB

        MON -->|"Performance degradation or relevant critical alarm"| RB["Rollback Engine"]

        HIST -->|"Retrieve previous configuration"| RB

        RB -->|"Check current configuration revision"| DB

        RB -->|"Request guarded restoration"| ACT

        RB -->|"Record rollback result"| DB

    end

    CLIENT <-->|"R1 requests and replies"| SMO
    SMO -->|"Subscribed PM, FM and CM callbacks"| RX

    classDef blue fill:#102440,stroke:#60a5fa,color:#dbeafe

    class CFG,APP,MGR,REG,CLIENT,RX,Q,W,DP,DB,MOD,RULE,AI,ACT,SMO blue
    class PM,FM,CM,REF,MON,MW,RB,HIST blue

    style RAP fill:#0b1628,stroke:#60a5fa,color:#dbeafe
