from collections import defaultdict


class IncidentMemory:
    """
    Store and query historical incidents with efficient lookups.
    
    Incidents are indexed by service for fast retrieval and can be
    efficiently searched by similarity threshold.
    """

    def __init__(self):

        self.incidents = []

        # index by service for faster lookup
        self.service_index = defaultdict(list)

        # index by incident_id for deduplication
        self.id_index = set()

    def add_incident(
        self,
        incident_id,
        fingerprint,
        remediation,
        service
    ):
        """
        Add an incident to memory.
        
        Args:
            incident_id: Unique identifier for incident
            fingerprint: Behavioral fingerprint dict
            remediation: Remediation action string
            service: Primary affected service
        """

        # skip duplicates
        if incident_id in self.id_index:
            return

        self.id_index.add(incident_id)

        incident = {
            "incident_id": incident_id,
            "fingerprint": fingerprint,
            "remediation": remediation,
            "service": service,
        }

        self.incidents.append(incident)

        # add to service index
        self.service_index[service].append(
            incident
        )

    def get_all(self):
        """
        Return all incidents (for backward compatibility).
        
        Returns:
            List of incident dicts in insertion order
        """
        return self.incidents

    def query_by_service(self, service):
        """
        Retrieve all incidents for a specific service.
        
        Args:
            service: Service name to query
            
        Returns:
            List of incident dicts matching service
        """
        return self.service_index.get(service, [])

    def query_recent(self, limit=500):
        """
        Retrieve most recent incidents.
        
        Args:
            limit: Maximum number to return
            
        Returns:
            List of most recent incidents
        """
        return self.incidents[-limit:]

    def query_by_services(self, services):
        """
        Retrieve incidents matching any service in list.
        
        Args:
            services: List of service names
            
        Returns:
            List of incidents matching any service
        """
        results = []
        seen = set()

        for service in services:
            for incident in self.service_index.get(
                service,
                []
            ):
                if (
                    incident["incident_id"]
                    not in seen
                ):
                    results.append(incident)
                    seen.add(
                        incident["incident_id"]
                    )

        return results

    def get_statistics(self):
        """
        Return memory statistics.
        
        Returns:
            Dict with counts and service distribution
        """
        return {
            "total_incidents": len(self.incidents),
            "unique_services": len(
                self.service_index
            ),
            "service_distribution": {
                svc: len(incidents)
                for svc, incidents in (
                    self.service_index.items()
                )
            },
        }
