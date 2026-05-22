class TopologyMapper:

    def __init__(self):

        self.alias_map = {}

    def process_event(self, event):

        if event.get("kind") != "topology":
            return

        if event.get("change") != "rename" and not (
            event.get("from_") and event.get("to")
        ) and not (
            event.get("old_service") and event.get("new_service")
        ):
            return

        old = event.get("from_") or event.get("old_service") or event.get("old")
        new = event.get("to") or event.get("new_service") or event.get("new")

        if not old or not new:
            return

        self.alias_map[old] = new

    def resolve(self, service):

        seen = set()
        current = service

        while current in self.alias_map and current not in seen:
            seen.add(current)
            current = self.alias_map[current]

        return current