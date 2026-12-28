"""Display the reports already stored by a running server."""
import json
from urllib.request import urlopen
import pandas as pd

if __name__ == "__main__":
    with urlopen("http://127.0.0.1:8000/registry", timeout=10) as response:
        jobs = json.load(response)
    for job, entry in jobs.items():
        for report in entry["reports"]:
            print(entry["kind"].upper(), job)
            print(pd.DataFrame(report["dataframe"]).to_string(index=False))
