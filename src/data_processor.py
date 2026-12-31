"""Populate a worker's table and extract events. Routing belongs to RappEngine."""
from .pm import PM
from .fm import FM
from .cm import CM


class DataProcessor:
    def __init__(self):
        self.parsers = {"fm": FM(), "cm": CM(), "pm": PM()}

    def process(self, kind, payload, frame):
        parser = self.parsers[kind]
        parser.populate(payload, frame)
        frame.replace({float("nan"): None}, inplace=True)
        return list(parser.parse(frame))
