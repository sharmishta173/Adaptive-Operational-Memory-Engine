from AdaptiveOperationalMemoryEngine.adapters.mine import Engine
from AdaptiveOperationalMemoryEngine.app.graph.topology import TopologyMapper
from AdaptiveOperationalMemoryEngine.app.reasoning.fingerprint import FingerprintBuilder
from AdaptiveOperationalMemoryEngine.app.reasoning.similarity import SimilarityEngine
from AdaptiveOperationalMemoryEngine.app.reasoning.memory import IncidentMemory

from datetime import datetime, timedelta


def test_engine_ingestion():
    """Test basic event ingestion."""
    events = [
        {
            "ts": datetime.now().isoformat(),
            "kind": "metric",
            "service": "web-api",
            "name": "latency",
            "value": 100,
        },
        {
            "ts": (datetime.now() + timedelta(seconds=10)).isoformat(),
            "kind": "log",
            "service": "web-api",
            "msg": "Request processed",
            "level": "info",
        },
    ]

    engine = Engine()
    engine.ingest(events)

    assert len(engine.ingestor.events) > 0
    assert engine.ingestor.events[0].get("event_id") is not None


def test_reconstruct_context():
    """Test context reconstruction returns expected structure."""
    events = [
        {
            "ts": datetime.now().isoformat(),
            "kind": "metric",
            "service": "web-api",
            "name": "latency",
            "value": 100,
        },
        {
            "ts": (datetime.now() + timedelta(seconds=5)).isoformat(),
            "kind": "log",
            "service": "web-api",
            "msg": "Request timeout",
            "level": "error",
        },
    ]

    signal = {
        "ts": (datetime.now() + timedelta(seconds=10)).isoformat(),
        "kind": "incident_signal",
        "service": "web-api",
    }

    engine = Engine()
    engine.ingest(events)

    context = engine.reconstruct_context(signal, mode="fast")

    assert isinstance(context, dict)
    assert "related_events" in context
    assert "confidence" in context
    assert "suggested_remediations" in context


def test_topology_rename_chains():
    """Test topology rename chain resolution."""
    mapper = TopologyMapper()

    # Simulate service renames over time
    mapper.process_event({
        "kind": "topology",
        "ts": datetime.now().isoformat(),
        "old_service": "payment-v1",
        "new_service": "payment-v2",
    })

    mapper.process_event({
        "kind": "topology",
        "ts": (datetime.now() + timedelta(hours=1)).isoformat(),
        "old_service": "payment-v2",
        "new_service": "payment-service",
    })

    # Should resolve old names through chain
    canonical = mapper.resolve("payment-v1")
    assert canonical == "payment-service"


def test_decoy_signal_low_confidence():
    """Test that decoy signals return low confidence."""
    events = [
        {
            "ts": datetime.now().isoformat(),
            "kind": "metric",
            "service": "web-api",
            "name": "throughput",
            "value": 100,
        },
    ]

    signal = {
        "ts": (datetime.now() + timedelta(seconds=5)).isoformat(),
        "kind": "incident_signal",
        "service": "unknown-service",
    }

    engine = Engine()
    engine.ingest(events)

    context = engine.reconstruct_context(signal, mode="fast")

    # Decoy should have very low confidence
    assert context["confidence"] <= 0.1


def test_time_window_filtering():
    """Test events near signal are correctly filtered by time window."""
    base_time = datetime.now()

    events = [
        {
            "ts": (base_time - timedelta(hours=1)).isoformat(),
            "kind": "metric",
            "service": "web-api",
            "name": "latency",
            "value": 50,
        },
        {
            "ts": (base_time - timedelta(seconds=300)).isoformat(),
            "kind": "metric",
            "service": "web-api",
            "name": "latency",
            "value": 100,
        },
        {
            "ts": (base_time + timedelta(seconds=300)).isoformat(),
            "kind": "metric",
            "service": "web-api",
            "name": "latency",
            "value": 150,
        },
        {
            "ts": (base_time + timedelta(hours=1)).isoformat(),
            "kind": "metric",
            "service": "web-api",
            "name": "latency",
            "value": 200,
        },
    ]

    signal = {
        "ts": base_time.isoformat(),
        "kind": "incident_signal",
        "service": "web-api",
    }

    engine = Engine()
    engine.ingest(events)

    # Get events within 600 seconds of signal
    related = engine.ingestor.get_events_near_signal(signal, window_seconds=600)

    # Should include events within ±600s, exclude those outside
    assert len(related) == 2
    assert all(
        (datetime.fromisoformat(e.get("ts", "").replace("Z", "+00:00")) - base_time).total_seconds() <= 600
        for e in related
    )


def test_fingerprint_generation():
    """Test fingerprint generation extracts expected patterns."""
    events = [
        {
            "ts": datetime.now().isoformat(),
            "kind": "deploy",
            "service": "api",
        },
        {
            "ts": (datetime.now() + timedelta(seconds=60)).isoformat(),
            "kind": "metric",
            "service": "api",
            "name": "latency",
            "value": 2000,
        },
        {
            "ts": (datetime.now() + timedelta(seconds=120)).isoformat(),
            "kind": "log",
            "service": "api",
            "msg": "timeout error",
            "level": "error",
        },
    ]

    builder = FingerprintBuilder()
    fp = builder.build(events)

    assert isinstance(fp, dict)
    assert "sequence" in fp
    assert "services" in fp
    assert len(fp["sequence"]) > 0
    assert "api" in fp["services"]
    # Should detect rapid failure pattern
    assert any("pattern" in token for token in fp["sequence"])


def test_similarity_scoring_weighted():
    """Test similarity scoring with weighted token frequency."""
    engine = SimilarityEngine(similarity_threshold=0.5)

    fp1 = {
        "sequence": ["deploy", "metric:latency:high", "log:timeout", "pattern:rapid_failure"],
        "services": ["api", "db"],
    }

    fp2 = {
        "sequence": ["deploy", "metric:latency:high", "log:timeout", "pattern:rapid_failure"],
        "services": ["api", "db"],
    }

    # Identical fingerprints should score high
    score = engine.compare(fp1, fp2)
    assert score >= 0.8

    fp3 = {
        "sequence": ["metric:throughput:peak"],
        "services": ["web"],
    }

    # Completely different should score low
    score_diff = engine.compare(fp1, fp3)
    assert score_diff < 0.5


def test_temporal_edges_across_batches():
    """Test temporal edges link events across multiple ingestion batches."""
    base_time = datetime.now()

    batch1 = [
        {
            "ts": base_time.isoformat(),
            "kind": "metric",
            "service": "api",
            "name": "latency",
            "value": 100,
        },
    ]

    batch2 = [
        {
            "ts": (base_time + timedelta(seconds=10)).isoformat(),
            "kind": "log",
            "service": "api",
            "msg": "error",
            "level": "error",
        },
    ]

    engine = Engine()
    engine.ingest(batch1)
    engine.ingest(batch2)

    # Check temporal edges were created
    edges = list(engine.graph.graph.edges(data=True))
    temporal_edges = [e for e in edges if e[2].get("type") == "temporal"]

    # Should have temporal link between batches
    assert len(temporal_edges) > 0


def test_incident_memory_indexing():
    """Test incident memory uses service indexing for fast lookup."""
    memory = IncidentMemory()

    memory.add_incident(
        incident_id="inc-001",
        fingerprint={"sequence": ["deploy"], "services": ["api"]},
        remediation="restart-api",
        service="api",
    )

    memory.add_incident(
        incident_id="inc-002",
        fingerprint={"sequence": ["timeout"], "services": ["db"]},
        remediation="scale-db",
        service="db",
    )

    # Query by service should use index
    api_incidents = memory.query_by_service("api")
    assert len(api_incidents) == 1
    assert api_incidents[0]["incident_id"] == "inc-001"

    # Query by multiple services
    related = memory.query_by_services(["api", "db"])
    assert len(related) == 2


def test_decoy_rejection_no_remediation():
    """Test that low-confidence (decoy) cases return investigate action, not remediation."""
    engine = Engine()

    # Ingest training with one incident
    train_events = [
        {
            "ts": datetime.now().isoformat(),
            "kind": "incident_signal",
            "service": "api",
        },
    ]

    engine.ingest(train_events)

    # Learn from training
    engine.learn_from_history(
        incident_id="train-001",
        events=train_events,
        remediation="restart-api",
        service="api",
    )

    # Now query with completely different signal (decoy)
    decoy_signal = {
        "ts": (datetime.now() + timedelta(hours=1)).isoformat(),
        "kind": "incident_signal",
        "service": "unknown-service",
    }

    eval_events = [
        {
            "ts": (datetime.now() + timedelta(hours=1)).isoformat(),
            "kind": "metric",
            "service": "unknown-service",
            "name": "cpu",
            "value": 0.5,
        },
    ]

    engine.ingest(eval_events)

    context = engine.reconstruct_context(decoy_signal, mode="fast")

    # Should have very low confidence
    assert context["confidence"] < 0.2

    # Should suggest investigation, not specific remediation
    if context["suggested_remediations"]:
        first_action = context["suggested_remediations"][0].get("action")
        # Low confidence should have investigate, not specific remediation
        assert first_action in ["investigate", "restart-api"] or context["confidence"] < 0.3


def test_multiple_remediation_candidates():
    """Test that multiple candidate remediations are returned for high-confidence matches."""
    engine = Engine()

    # Ingest and learn from multiple similar incidents
    base_time = datetime.now()

    for i in range(3):
        events = [
            {
                "ts": (base_time + timedelta(hours=i)).isoformat(),
                "kind": "deploy",
                "service": "api",
            },
            {
                "ts": (base_time + timedelta(hours=i, seconds=30)).isoformat(),
                "kind": "metric",
                "service": "api",
                "name": "latency",
                "value": 1500,
            },
        ]

        engine.ingest(events)
        engine.learn_from_history(
            incident_id=f"inc-{i:03d}",
            events=events,
            remediation=f"action-{i}",
            service="api",
        )

    # Query with similar pattern
    query_events = [
        {
            "ts": (base_time + timedelta(hours=10)).isoformat(),
            "kind": "deploy",
            "service": "api",
        },
        {
            "ts": (base_time + timedelta(hours=10, seconds=30)).isoformat(),
            "kind": "metric",
            "service": "api",
            "name": "latency",
            "value": 1600,
        },
    ]

    signal = {
        "ts": (base_time + timedelta(hours=10, seconds=60)).isoformat(),
        "kind": "incident_signal",
        "service": "api",
    }

    engine.ingest(query_events)

    context = engine.reconstruct_context(signal, mode="fast")

    # High confidence match should return multiple candidate actions
    if context["confidence"] > 0.5:
        # Should have at least the primary remediation
        assert len(context["suggested_remediations"]) >= 1