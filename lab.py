"""Offline model of release checks. No external calls, production data or SDKs."""
from dataclasses import dataclass, field


@dataclass
class Catalog:
    """Mutable tags and available artifacts use fictional IDs."""
    tag: str = "artifact-A"
    available: set = field(default_factory=lambda: {"artifact-A", "artifact-B"})
    query_error: bool = False

    def lookup(self, item):
        if self.query_error:
            raise TimeoutError("simulated lookup interruption")
        return item in self.available


def release(item, catalog, migrate, rollout):
    # Both failure inputs stop before either side effect. The distinction
    # between failure reasons is observed in the lab inputs, not emitted here.
    try:
        if not catalog.lookup(item):
            return "not_verified"
    except TimeoutError:
        return "not_verified"
    if not migrate():
        return "migration_failed"
    return "started" if rollout(item) else "artifact_unavailable_at_start"
