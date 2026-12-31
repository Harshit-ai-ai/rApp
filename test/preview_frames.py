"""Offline preview using the same tables and processors as the workers."""
from pathlib import Path
import json
from src.config import read_config
from src.frames import FrameBuilder
from src.data_processor import DataProcessor


def main():
    frames = FrameBuilder(read_config())
    processor = DataProcessor()
    for kind in ("pm", "fm", "cm"):
        frame = frames.empty(kind)
        print(kind.upper(), "before reading JSON", frame.shape)
        print("Columns", ", ".join(frame.columns))
        payload = json.loads(Path(__file__).with_name(f"sample_{kind}_report.json").read_text())
        processor.process(kind, payload, frame)
        print("After processing", frame.shape)
        print(frame.to_string(index=False), "\n")


if __name__ == "__main__":
    main()
