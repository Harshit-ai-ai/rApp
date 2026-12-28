"""Convert the mock JSON to tabular records inside a parsing worker."""
import pandas as pd
from .identifiers import cell


class FrameBuilder:
    @staticmethod
    def build(kind, payload):
        rows = []
        if kind == "pm":
            for period in payload["rops"]:
                for element in period["managedElements"]:
                    for obj in element["counterInfo"]:
                        row = dict(target=cell(obj["objectInstance"]), startTime=period["startTime"],
                                   endTime=period["endTime"], suspect=element.get("suspect", False))
                        for counter in obj["counters"]:
                            name = counter["counterName"]
                            if name in row:
                                raise ValueError("Repeated or reserved PM column")
                            row[name] = counter["value"]
                        rows.append(row)
        elif kind == "fm":
            rows = payload["notifications"]
        else:
            rows = [dict(target=cell(payload["href"]), eventTime=payload["eventTime"],
                         sequenceNo=payload["sequenceNo"], parameter=k, value=v)
                    for change in payload["attributeListValueChanges"] for k, v in change.items()]
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("Expected a list of records")
        frame = pd.DataFrame(rows, dtype=object)
        return frame.where(frame.notna(), None)
