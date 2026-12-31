import logging
from .logger import log
class Actuator:
    """Local simulation of an SMO conditional write and readback."""
    def __init__(self, initial):
        self.initial = initial
        self.cells = {}

    def read(self, target):
        return self.cells.get(target, (self.initial, 0))

    def write(self, target, expected, value):
        if self.read(target) != expected:
            raise ValueError("Configuration changed. Re-evaluate first.")
        self.cells[target] = (value, expected[1] + 1)
        log("config.written", target=target, previous=expected[0], value=value, revision=expected[1]+1)
        return self.read(target)

    def request(self, target, expected, value, reason):
        from test.mockSMO import CM
        from .identifiers import PARAM
        if self.read(target) != expected:
            raise ValueError("Configuration changed before submission")
        return CM.write_request_action(
            [dict(objectInstance=target, attribute=PARAM, value=value)], reason)
