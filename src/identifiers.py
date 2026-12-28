from datetime import datetime

PARAM = "cioRsrpOffsetSsb"


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not dt.tzinfo:
        raise ValueError("Timezone required")
    return dt.timestamp()


def cell(name):
    return name.lstrip("/").replace(",NRCellCU=", ",NRCell=")
