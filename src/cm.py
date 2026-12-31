from .frames import append_row
from .identifiers import PARAM, cell, stamp


class CM:
    def populate(self, payload, frame):
        for change in payload["attributeListValueChanges"]:
            for parameter, value in change.items():
                # Optional configured fields come from the notification envelope.
                row = {name: payload.get(name) for name in frame.columns}
                row.update(target=cell(payload["href"]), eventTime=payload["eventTime"],
                           sequenceNo=payload["sequenceNo"], parameter=parameter, value=value)
                append_row(frame, row)

    def parse(self, frame):
        # The last matching value is current in the mock format.
        for row in reversed(frame.to_dict("records")):
            if row["parameter"] == PARAM:
                yield row["target"], stamp(row["eventTime"]), (int(row["sequenceNo"]), int(row["value"]))
                break
