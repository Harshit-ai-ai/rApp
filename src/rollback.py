class RollbackEngine:
    def __init__(self, actuator):
        self.actuator = actuator

    def rollback(self, window, reason):
        expected = (window.applied, window.revision)
        if self.actuator.read(window.target) != expected:
            window.status = "SUPERSEDED"
            window.reason = "Newer configuration preserved"
            return
        actual = self.actuator.write(window.target, expected, window.previous)
        window.status = "ROLLED_BACK" if actual == (window.previous, window.revision + 1) else "RESTORE_FAILED"
        window.reason = reason
