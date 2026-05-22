from bisect import bisect_left, bisect_right
from copy import deepcopy
from datetime import timedelta

from .topology import TopologyMapper

from ..utils.time import (
    parse_timestamp,
)


class GraphIngestor:

    def __init__(self, graph):

        self.graph = graph

        self.topology = TopologyMapper()

        self.events = []
        self.sorted_events = []
        self._insert_counter = 0

    def ingest(self, events):

        for event in events:

            event_copy = deepcopy(event)

            # process topology updates
            self.topology.process_event(event_copy)

            # resolve canonical service name
            if "service" in event_copy:

                event_copy["canonical_service"] = (
                    self.topology.resolve(
                        event_copy["service"]
                    )
                )

            # add to graph and preserve stable event_id
            event_id = self.graph.add_event(event_copy)
            event_copy["event_id"] = event_id

            # local event storage
            self.events.append(event_copy)

            # maintain sorted event index by timestamp
            ts = None
            try:
                ts = parse_timestamp(event["ts"])
            except Exception:
                pass

            if ts is not None:
                index = bisect_left(self.sorted_events, (ts, self._insert_counter, event_copy))
                self.sorted_events.insert(index, (ts, self._insert_counter, event_copy))
                self._insert_counter += 1

    def get_events_near_signal(
        self,
        signal,
        window_seconds=600
    ):

        try:
            signal_ts = parse_timestamp(signal["ts"])
        except Exception:
            return []

        lower_bound = signal_ts - timedelta(seconds=window_seconds)
        upper_bound = signal_ts + timedelta(seconds=window_seconds)

        start = bisect_left(self.sorted_events, (lower_bound, -1, None))
        end = bisect_right(self.sorted_events, (upper_bound, self._insert_counter + 1, None))

        return [event for ts, _, event in self.sorted_events[start:end]]
