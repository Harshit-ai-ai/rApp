class RollbackEngine:
    def __init__(self, actuator, actions):
        self.actions = actions
        self.actuator = actuator

    def rollback(self, window, reason):
        expected = (window.applied, window.revision)
        if self.actuator.read(window.target) != expected:
            window.status = "SUPERSEDED"
            window.reason = "Newer configuration preserved"
            return
        self.actions.submit(window.target, expected, window.previous, window.baseline, reason, window)
        window.status = "ROLLBACK_PENDING"
        window.reason = reason
