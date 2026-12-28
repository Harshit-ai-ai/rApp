from .identifiers import PARAM, stamp


class CM:
    def parse(self, frame):
        # The last matching value is current in the mock format.
        for row in reversed(frame.to_dict("records")):
            if row["parameter"] == PARAM:
                yield row["target"], stamp(row["eventTime"]), (int(row["sequenceNo"]), int(row["value"]))
                break
