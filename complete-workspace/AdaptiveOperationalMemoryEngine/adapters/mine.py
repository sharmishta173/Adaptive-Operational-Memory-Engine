from pathlib import Path
import sys

# benchmark root
BENCH_ROOT = (
    Path(__file__)
    .resolve()
    .parents[2]
    / "bench-p02-context"
)

sys.path.insert(0, str(BENCH_ROOT))

from adapter import Adapter

from ..app.graph.memory_graph import (
    OperationalMemoryGraph
)

from ..app.graph.ingest import (
    GraphIngestor
)

from ..app.graph.temporal import (
    build_temporal_edges
)

from ..app.reasoning.reconstruct import (
    ContextReconstructor
)


class Engine(Adapter):

    def __init__(self):

        self.graph = (
            OperationalMemoryGraph()
        )

        self.ingestor = (
            GraphIngestor(self.graph)
        )

        self.reconstructor = (
            ContextReconstructor(
                graph=self.graph
            )
        )

        self.events = []

    def ingest(
        self,
        events
    ):

        events = list(events)

        self.ingestor.ingest(events)

        build_temporal_edges(
            self.graph,
        )

        self.events.extend(events)

        for event in events:

            if (
                event.get("kind")
                == "incident_signal"
            ):

                incident_id = event.get(
                    "incident_id",
                    f"incident-{len(self.events)}"
                )

                service = event.get(
                    "service",
                    "unknown"
                )

                related_events = (
                    self.ingestor.get_events_near_signal(
                        event,
                        window_seconds=1800
                    )
                )

                remediation = "rollback"

                for nearby in related_events:

                    if (
                        nearby.get("kind")
                        == "remediation"
                    ):

                        remediation = nearby.get(
                            "action",
                            "rollback"
                        )

                        break

                self.reconstructor.learn_from_history(
                    incident_id=incident_id,
                    events=related_events,
                    remediation=remediation,
                    service=service,
                )

    def reconstruct_context(
        self,
        signal,
        mode="fast"
    ):

        related_events = (
            self.ingestor.get_events_near_signal(
                signal
            )
        )

        return self.reconstructor.reconstruct(
            signal,
            related_events
        )

    def learn_from_history(
        self,
        incident_id,
        events,
        remediation,
        service,
    ):

        self.reconstructor.learn_from_history(
            incident_id=incident_id,
            events=events,
            remediation=remediation,
            service=service,
        )

    def close(self):

        pass