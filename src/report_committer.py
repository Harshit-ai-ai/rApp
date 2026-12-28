class ReportCommitter:
    """Store raw and parsed data together after ordered routing."""
    def __init__(self, engine, registry, processor):
        self.engine = engine
        self.registry = registry
        self.processor = processor

    def commit(self, kind, future):
        payload, frame, events = future.result()
        rows = frame.to_dict("records")
        if kind == "pm":
            items = [c for p in payload["rops"] for e in p["managedElements"]
                     for obj in e["counterInfo"] for c in obj["counters"]]
        elif kind == "fm":
            items = payload["notifications"]
        else:
            items = payload["attributeListValueChanges"]
        modes, predictions = self.processor.route(self.engine, kind, events, rows)
        result = dict(type=kind, items_processed=len(items), items=items,
                      events_parsed=len(events), modes=modes, predictions=predictions,
                      frame_shape=list(frame.shape))
        self.registry.store(kind, payload, rows, events, result)
        return result
