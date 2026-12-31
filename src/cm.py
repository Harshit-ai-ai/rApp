from .frames import append_row
from .identifiers import cell
from .identifiers import PARAM, stamp


class CM:
    def populate(self, payload, frame):
        for change in payload["attributeListValueChanges"]:
            for parameter, value in change.items():
                append_row(frame, dict(target=cell(payload["href"]), eventTime=payload["eventTime"],
                                       sequenceNo=payload["sequenceNo"], parameter=parameter, value=value))

    def parse(self, frame):
        # The last matching value is current in the mock format.
        for row in reversed(frame.to_dict("records")):
            if row["parameter"] == PARAM:
                yield row["target"], stamp(row["eventTime"]), (int(row["sequenceNo"]), int(row["value"]))
                break
