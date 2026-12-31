import csv
import logging
import os
from pathlib import Path

from .config import ROOT
from .logger import log


def save_frame(kind, frame):

    if kind not in {"pm", "fm", "cm"}:
        raise ValueError("Unknown report type")

    folder = Path(os.getenv("RAPP_CSV_DIR") or ROOT / "csv")

    path = folder / f"{kind}.csv"

    try:
        folder.mkdir(parents=True, exist_ok=True)

        with path.open("a+", encoding="utf-8", newline="") as output:

            output.seek(0)

            header = next(csv.reader(output), None)

            if header is not None and header != list(frame.columns):
                raise ValueError(
                    "CSV columns changed. Rename the existing file first."
                )

            output.seek(0, 2)

            frame.to_csv(
                output,
                header=header is None,
                index=False
            )

    except (OSError, ValueError, csv.Error) as exc:

        log(
            "csv.failed",
            logging.ERROR,
            kind=kind,
            reason=str(exc)
        )

        return False

    log(
        "csv.saved",
        kind=kind,
        rows=len(frame),
        file=path.name
    )

    return True