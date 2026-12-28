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
        return self.read(target)
