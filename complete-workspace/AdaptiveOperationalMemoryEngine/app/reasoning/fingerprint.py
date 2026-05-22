from datetime import datetime

from ..utils.time import parse_timestamp


class FingerprintBuilder:

    IMPORTANT_KINDS = {
        "deploy",
        "metric",
        "log",
        "incident_signal",
        "remediation",
    }

    def parse_ts(self, ts):

        try:
            return parse_timestamp(
                ts
            )
        except Exception:
            return None

    def build(self, events):

        sequence = []
        services = set()

        # temporal tracking
        deploy_ts = None
        timeout_ts = None
        error_ts = None
        latency_events = []
        error_rate_events = []
        cpu_events = []
        memory_events = []

        ordered_events = sorted(
            events,
            key=lambda e: self.parse_ts(
                e.get("ts", "")
            ) or datetime.min
        )

        for event in ordered_events:

            kind = event.get("kind")

            if kind not in self.IMPORTANT_KINDS:
                continue

            canonical_service = event.get(
                "canonical_service",
                event.get("service", "unknown")
            )

            services.add(canonical_service)
            token = kind

            # metric events
            if kind == "metric":

                metric_name = event.get(
                    "name",
                    "metric"
                ).lower()

                value = event.get(
                    "value",
                    0
                )

                # latency metrics
                if "latency" in metric_name:

                    latency_events.append(value)

                    if value > 1000:
                        severity = "critical"
                    elif value > 300:
                        severity = "high"
                    else:
                        severity = "normal"

                    token += (
                        f":latency:{severity}"
                    )

                # error rate metrics
                elif "error" in metric_name or "error_rate" in metric_name:

                    error_rate_events.append(value)

                    if value > 0.5:
                        severity = "critical"
                    elif value > 0.2:
                        severity = "high"
                    else:
                        severity = "normal"

                    token += (
                        f":error_rate:{severity}"
                    )

                # cpu / resource saturation
                elif "cpu" in metric_name or "utilization" in metric_name:

                    cpu_events.append(value)

                    if value > 0.85:
                        severity = "saturation"
                    elif value > 0.70:
                        severity = "elevated"
                    else:
                        severity = "normal"

                    token += (
                        f":cpu:{severity}"
                    )

                # memory pressure
                elif "memory" in metric_name or "heap" in metric_name:

                    memory_events.append(value)

                    if value > 0.90:
                        severity = "critical"
                    elif value > 0.75:
                        severity = "high"
                    else:
                        severity = "normal"

                    token += (
                        f":memory:{severity}"
                    )

                # throughput/request rate
                elif "request" in metric_name or "throughput" in metric_name:

                    if value > 10000:
                        severity = "peak"
                    elif value > 5000:
                        severity = "high"
                    else:
                        severity = "normal"

                    token += (
                        f":throughput:{severity}"
                    )

                else:
                    token += f":{metric_name}"

            # log events
            elif kind == "log":

                msg = event.get(
                    "msg",
                    ""
                ).lower()

                if "timeout" in msg:

                    token += ":timeout"
                    timeout_ts = self.parse_ts(
                        event.get("ts")
                    )

                elif "throttle" in msg or "rate_limit" in msg:

                    token += ":throttled"

                elif "exception" in msg or "error" in msg:

                    token += ":exception"
                    error_ts = self.parse_ts(
                        event.get("ts")
                    )

                elif "panic" in msg or "crash" in msg or "oom" in msg:

                    token += ":crash"

                elif "retry" in msg or "backoff" in msg:

                    token += ":retry"

                else:

                    level = event.get(
                        "level",
                        "info"
                    )

                    token += f":{level}"

            # deploy events
            elif kind == "deploy":

                token += ":deploy"
                deploy_ts = self.parse_ts(
                    event.get("ts")
                )

            # remediation events
            elif kind == "remediation":

                action = event.get(
                    "action",
                    "unknown"
                )

                token += f":{action}"

            sequence.append(token)

        # -----------------------------------
        # TEMPORAL FAILURE DENSITY SIGNALS
        # -----------------------------------

        # rapid deployment failure
        if deploy_ts and timeout_ts:

            delta = (
                timeout_ts - deploy_ts
            ).total_seconds()

            if delta <= 120:
                sequence.append(
                    "pattern:rapid_failure"
                )
            elif delta > 1800:
                sequence.append(
                    "pattern:slow_failure"
                )

        # latency degradation pattern
        if len(latency_events) >= 2:

            increasing = all(
                latency_events[i]
                <= latency_events[i + 1]
                for i in range(
                    len(latency_events) - 1
                )
            )

            if increasing:
                sequence.append(
                    "pattern:slow_degradation"
                )

        # cascading error increase
        if len(error_rate_events) >= 2:

            increasing = all(
                error_rate_events[i]
                <= error_rate_events[i + 1]
                for i in range(
                    len(error_rate_events) - 1
                )
            )

            if increasing:
                sequence.append(
                    "pattern:cascading_errors"
                )

        # resource exhaustion detection
        if cpu_events and any(v > 0.85 for v in cpu_events):
            sequence.append(
                "pattern:cpu_saturation"
            )

        if memory_events and any(v > 0.90 for v in memory_events):
            sequence.append(
                "pattern:memory_pressure"
            )

        # transient spike pattern
        if (
            latency_events and
            len(latency_events) >= 2 and
            max(latency_events) > 3 * sum(latency_events) / len(latency_events)
        ):
            sequence.append(
                "pattern:transient_spike"
            )

        return {
            "sequence": sequence,
            "services": list(services),
        }
