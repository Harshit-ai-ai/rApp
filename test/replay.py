"""Replay the supplied mock reports against a running local rApp."""
import json
from pathlib import Path
from urllib.request import Request, urlopen

if __name__ == "__main__":
    for kind in ("pm", "fm", "cm"):
        path = Path(__file__).with_name(f"sample_{kind}_report.json")
        request = Request(f"http://127.0.0.1:8000/callbacks/{kind}",
                          data=path.read_bytes(),
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=10) as response:
            result = json.load(response)
        print(f"{kind.upper()}: {result['items_processed']} items processed")
<<<<<<< HEAD
=======
        for prediction in result["predictions"]:
            print(prediction["target"], prediction["load"], prediction["score"])
>>>>>>> e19bf14 (rapp skeleton including model)
