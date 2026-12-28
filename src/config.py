import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "sys_config.txt"


class ConfigLoader:
    @staticmethod
    def read_config():
        try:
            with CONFIG_PATH.open(encoding="utf-8") as stream:
                return json.load(stream)["systemConfiguration"]
        except (OSError, ValueError, KeyError) as exc:
            raise RuntimeError(f"Cannot read {CONFIG_PATH}: {exc}") from exc


read_config = ConfigLoader.read_config
