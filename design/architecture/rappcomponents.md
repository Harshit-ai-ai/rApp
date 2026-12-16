flowchart TB
S("SMO / Non-RT RIC<br/>framework")
subgraph app["rApp"]
I("Initialization and settings") -->|Request subscriptions| M("Subscription manager")
F("FastAPI callback receiver") -->|Save identified report| B[("Report inbox")]
F -->|Resolve callback key| G[("Subscription registry")]
M -->|Save callback keys and job IDs| G
B -->|Claim next eligible report| W("Worker pool")
W --> D("Data processor")
D -->|Validated input| O("Optimization service")
O -->|Select engine| A("Predefined algorithm")
O -->|Select engine| N("AI model")
A -->|Recommendation| C("Configuration controller")
N -->|Recommendation| C
C -->|Approved change| R("R1 client")
M -->|Create or cancel jobs| R
end
S -->|Push report to callback URL| F
S <-->|R1 requests and replies| R
style app fill:#0b1727,stroke:#72aff2,color:#f3f4f6
