flowchart TB
    SMO["SMO / Non-RT RIC framework"]

    subgraph RAP["rApp"]

        CFG["Input configuration"] --> APP["app"]

        APP -->|"Share managedElements and settings"| MGR["rapp_mgr"]
        APP -->|"Create worker_count threads and pass settings"| W["Worker pool"]
        APP -->|"Configure monitoring duration and thresholds"| MON["Monitoring Engine"]
        APP -->|"Periodically check monitoring window expiry"| MON

        MGR -->|"Owns"| REG[("subscription_registry")]

        MGR -->|"Create PM subscription"| CLIENT["R1 client"]
        MGR -->|"Create FM subscription"| CLIENT
        MGR -->|"Create CM subscription"| CLIENT
        MGR -->|"Cancel subscriptions"| CLIENT

        RX["r1_adapter"] -->|"Resolve callback key"| MGR
        RX -->|"Enqueue identified report or configuration event"| Q[("Worker queue")]

        Q -->|"Claim eligible report"| W

        subgraph DP["Data Processor"]
            direction TB
            PM["PM Data Processor"]
            FM["FM Data Processor"]
            CM["CM Data Processor"]
        end

        W -->|"Dispatch report by data type"| DP

        DP <-->|"Store and retrieve network data"| DB[("networkDB / cellDB")]

        DP -->|"Processed optimization input"| RE["rappEngine"]

        RE -->|"1. Consume queued configuration changes for target"| Q
        RE <-->|"2. Refresh target state and revalidate"| DP

        RE -->|"3. Evaluate processed input and latest configuration"| MOD["Model"]

        MOD -->|"Recommendation"| ACT["actuator"]

        ACT -->|"Save previous configuration and baseline KPIs"| DP

        DP <-->|"Store and retrieve configuration changes"| HIST[("Configuration Change History")]

        ACT -->|"Apply approved configuration change"| CLIENT

        ACT -->|"Start monitoring after confirmed configuration change"| MON

        DP -->|"Processed KPIs, alarms and configuration updates"| MON

        MON <-->|"Request and retrieve baseline KPIs and cell state"| DP

        MON -->|"Successful monitoring: commit configuration change"| DP

        DP -->|"Mark change as COMMITTED after successful monitoring"| HIST

        MON -->|"Performance degradation or relevant critical alarm"| RB["Rollback Engine"]

        RB <-->|"Request previous configuration and current revision"| DP

        RB -->|"Request guarded restoration"| ACT

        RB -->|"Record rollback result"| DP

    end

    CLIENT <-->|"R1 requests and replies"| SMO
    SMO -->|"Subscribed PM, FM and CM callbacks"| RX

    classDef blue fill:#102440,stroke:#60a5fa,color:#dbeafe

    class CFG,APP,MGR,REG,CLIENT,RX,Q,W,DB,RE,MOD,ACT,SMO blue
    class PM,FM,CM,MON,RB,HIST blue

    style RAP fill:#0b1628,stroke:#60a5fa,color:#dbeafe
    style DP fill:#0d1d35,stroke:#60a5fa,color:#dbeafe,stroke-width:2px
    style MOD fill:#102440,stroke:#60a5fa,color:#dbeafe,stroke-width:2px
    style MON fill:#102440,stroke:#60a5fa,color:#dbeafe,stroke-width:2px
