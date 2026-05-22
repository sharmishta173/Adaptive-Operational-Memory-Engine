#!/usr/bin/env python3
"""Standalone demo for Adaptive Operational Memory Engine."""

from argparse import ArgumentParser
from datetime import datetime, timedelta

from AdaptiveOperationalMemoryEngine.adapters.mine import Engine


def sample_training_events():
    base = datetime.now() - timedelta(minutes=10)
    return [
        {
            "ts": (base + timedelta(seconds=0)).isoformat(),
            "kind": "deploy",
            "service": "payments-api",
        },
        {
            "ts": (base + timedelta(seconds=30)).isoformat(),
            "kind": "metric",
            "service": "payments-api",
            "name": "latency",
            "value": 1200,
        },
        {
            "ts": (base + timedelta(seconds=60)).isoformat(),
            "kind": "log",
            "service": "payments-api",
            "msg": "timeout error connecting to downstream database",
            "level": "error",
        },
        {
            "ts": (base + timedelta(seconds=90)).isoformat(),
            "kind": "remediation",
            "service": "payments-api",
            "action": "restart-payments-service",
        },
    ]


def sample_eval_events():
    base = datetime.now()
    return [
        {
            "ts": (base + timedelta(seconds=0)).isoformat(),
            "kind": "deploy",
            "service": "payments-api",
        },
        {
            "ts": (base + timedelta(seconds=30)).isoformat(),
            "kind": "metric",
            "service": "payments-api",
            "name": "latency",
            "value": 1400,
        },
        {
            "ts": (base + timedelta(seconds=60)).isoformat(),
            "kind": "log",
            "service": "payments-api",
            "msg": "request timeout during payment processing",
            "level": "error",
        },
    ]


def main():
    parser = ArgumentParser(description="Run a small Adaptive Operational Memory Engine demo.")
    parser.add_argument("--mode", choices=["fast", "deep"], default="fast", help="Inference mode for reconstruction.")
    args = parser.parse_args()

    engine = Engine()
    training_events = sample_training_events()
    engine.ingest(training_events)
    engine.learn_from_history(
        incident_id="demo-incident-001",
        events=training_events,
        remediation="restart-payments-service",
        service="payments-api",
    )

    evaluation_events = sample_eval_events()
    engine.ingest(evaluation_events)

    signal = {
        "ts": datetime.now().isoformat(),
        "kind": "incident_signal",
        "service": "payments-api",
    }

    context = engine.reconstruct_context(signal, mode=args.mode)

    print("\n=== Adaptive Operational Memory Engine Demo ===\n")
    print(f"Mode: {args.mode}")
    print(f"Context confidence: {context['confidence']:.2%}")
    print(f"Likely root cause: {context['likely_root_cause']}")
    print("Suggested remediations:")
    for item in context.get("suggested_remediations", []):
        print(f"  - {item['action']} (confidence={item['confidence']:.2f})")
    print("\nRelated events:")
    for event in context.get("related_events", []):
        print(f"  - {event.get('kind')} @ {event.get('ts')} service={event.get('service')}")
    print("\nCausal chain links:")
    for edge in context.get("causal_chain", []):
        print(f"  - {edge['cause_event_id']} -> {edge['effect_event_id']} (confidence={edge['confidence']})")
    print("\n=== Demo complete ===")


if __name__ == "__main__":
    main()
