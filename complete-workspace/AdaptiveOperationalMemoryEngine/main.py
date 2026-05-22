#!/usr/bin/env python
"""
Adaptive Operational Memory Engine - Demonstration Script

This script demonstrates:
1. Creating an Engine instance
2. Ingesting training events
3. Learning from historical incidents
4. Reconstructing context for new signals

Run with: python main.py
"""

from datetime import datetime, timedelta

from AdaptiveOperationalMemoryEngine.adapters.mine import Engine


def create_sample_events():
    """Create sample training events for demonstration."""
    base_time = datetime.now() - timedelta(days=1)
    
    return [
        {
            "ts": (base_time + timedelta(seconds=0)).isoformat(),
            "kind": "deploy",
            "service": "payment-api",
        },
        {
            "ts": (base_time + timedelta(seconds=30)).isoformat(),
            "kind": "metric",
            "service": "payment-api",
            "name": "latency",
            "value": 150,
        },
        {
            "ts": (base_time + timedelta(seconds=60)).isoformat(),
            "kind": "metric",
            "service": "payment-api",
            "name": "latency",
            "value": 500,
        },
        {
            "ts": (base_time + timedelta(seconds=90)).isoformat(),
            "kind": "metric",
            "service": "payment-api",
            "name": "error_rate",
            "value": 0.15,
        },
        {
            "ts": (base_time + timedelta(seconds=120)).isoformat(),
            "kind": "log",
            "service": "payment-api",
            "msg": "timeout error in payment processing",
            "level": "error",
        },
        {
            "ts": (base_time + timedelta(seconds=150)).isoformat(),
            "kind": "remediation",
            "service": "payment-api",
            "action": "restart-payment-service",
        },
    ]


def create_eval_events():
    """Create evaluation events similar to training but at different time."""
    base_time = datetime.now()
    
    return [
        {
            "ts": (base_time + timedelta(seconds=0)).isoformat(),
            "kind": "deploy",
            "service": "payment-api",
        },
        {
            "ts": (base_time + timedelta(seconds=30)).isoformat(),
            "kind": "metric",
            "service": "payment-api",
            "name": "latency",
            "value": 200,
        },
        {
            "ts": (base_time + timedelta(seconds=60)).isoformat(),
            "kind": "metric",
            "service": "payment-api",
            "name": "latency",
            "value": 600,
        },
        {
            "ts": (base_time + timedelta(seconds=90)).isoformat(),
            "kind": "metric",
            "service": "payment-api",
            "name": "error_rate",
            "value": 0.20,
        },
    ]


def main():
    """Demonstrate Engine usage."""
    print("=" * 70)
    print("Adaptive Operational Memory Engine - Demo")
    print("=" * 70)
    
    # Create engine instance
    print("\n[1] Creating Engine instance...")
    engine = Engine()
    print("    ✓ Engine created")
    
    # Ingest training events
    print("\n[2] Ingesting training events...")
    train_events = create_sample_events()
    engine.ingest(train_events)
    print(f"    ✓ Ingested {len(train_events)} training events")
    
    # Learn from historical incident
    print("\n[3] Learning from historical incident...")
    engine.learn_from_history(
        incident_id="incident-2026-05-18",
        events=train_events,
        remediation="restart-payment-service",
        service="payment-api",
    )
    print("    ✓ Historical incident learned and stored in memory")
    
    # Ingest evaluation events
    print("\n[4] Ingesting evaluation events...")
    eval_events = create_eval_events()
    engine.ingest(eval_events)
    print(f"    ✓ Ingested {len(eval_events)} evaluation events")
    
    # Create incident signal
    signal = {
        "ts": datetime.now().isoformat(),
        "kind": "incident_signal",
        "service": "payment-api",
    }
    
    # Reconstruct context
    print("\n[5] Reconstructing context for incident signal...")
    context = engine.reconstruct_context(signal, mode="fast")
    print("    ✓ Context reconstructed")
    
    # Display results
    print("\n" + "=" * 70)
    print("RECONSTRUCTION RESULTS")
    print("=" * 70)
    
    print(f"\nConfidence: {context['confidence']:.2%}")
    
    if context.get("similar_past_incidents"):
        print(f"\nSimilar Past Incidents: {len(context['similar_past_incidents'])}")
        for inc in context["similar_past_incidents"]:
            print(
                f"  - {inc['incident_id']}: "
                f"similarity={inc['similarity']:.2%}"
            )
    
    if context.get("suggested_remediations"):
        print(f"\nSuggested Remediations:")
        for remediation in context["suggested_remediations"]:
            print(
                f"  - Action: {remediation['action']} "
                f"(confidence={remediation['confidence']:.2%})"
            )
    
    print(f"\nLikely Root Cause: {context['likely_root_cause']}")
    
    if context.get("related_events"):
        print(f"\nRelated Events: {len(context['related_events'])}")
    
    if context.get("causal_chain"):
        print(f"Causal Chain Links: {len(context['causal_chain'])}")
    
    print(f"\nExplanation: {context['explain']}")
    
    print("\n" + "=" * 70)
    print("Demo completed successfully!")
    print("=" * 70)


if __name__ == "__main__":
    main()
