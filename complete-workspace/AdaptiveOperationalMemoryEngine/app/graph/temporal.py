from ..utils.time import parse_timestamp


def build_temporal_edges(
    graph,
):

    event_nodes = []

    for event_id, event_data in graph.iter_events():

        ts = event_data.get("ts")

        try:
            parsed_ts = parse_timestamp(ts)
        except Exception:
            continue

        event_nodes.append((parsed_ts, event_id))

    ordered_events = sorted(
        event_nodes,
        key=lambda item: item[0]
    )

    for i in range(
        len(ordered_events) - 1
    ):

        current_id = ordered_events[i][1]
        next_id = ordered_events[i + 1][1]

        graph.add_edge(
            current_id,
            next_id,
            "temporal"
        )
