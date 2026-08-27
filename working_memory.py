"""
Working Memory / Fact Base.

Holds the current facts for one scenario. Two kinds of facts are supported:

- "set" facts: a single current value (e.g. drought_risk=high). Asserting a
  new value for a fact already backed by a higher-priority rule is blocked;
  asserting one backed by a lower-priority rule overrides it. This is where
  priority-based conflict resolution actually happens -- the inference
  engine just calls into this.
- "append" facts: a growing list of values contributed by different rules
  (e.g. log_alert), used for advisory/logging conclusions that shouldn't
  compete with each other.

Facts supplied as the scenario's initial input are protected: no rule can
ever override a user/sensor-supplied fact, only add new derived facts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

INPUT_PRIORITY = float("inf")  # initial facts always outrank any rule


@dataclass
class FactRecord:
    value: Any
    priority: float
    source_rule_id: Optional[str]  # None for user/sensor-supplied input facts


class WorkingMemory:
    def __init__(self, initial_facts: Optional[Dict[str, Any]] = None):
        self._facts: Dict[str, FactRecord] = {}
        self._log_facts: Dict[str, List[FactRecord]] = {}
        for fact, value in (initial_facts or {}).items():
            self._facts[fact] = FactRecord(value=value, priority=INPUT_PRIORITY, source_rule_id=None)

    # -- reading --------------------------------------------------------

    def get(self, fact: str) -> Any:
        record = self._facts.get(fact)
        return record.value if record else None

    def has(self, fact: str) -> bool:
        return fact in self._facts

    def get_log(self, fact: str) -> List[Any]:
        return [r.value for r in self._log_facts.get(fact, [])]

    def snapshot(self) -> Dict[str, Any]:
        """All current 'set' facts, e.g. for display or the /diagnose response."""
        result = {fact: rec.value for fact, rec in self._facts.items()}
        for fact, records in self._log_facts.items():
            result[fact] = [r.value for r in records]
        return result

    # -- writing (called by the inference engine) ------------------------

    def assert_fact(self, fact: str, value: Any, priority: int, rule_id: str):
        """
        Try to set a 'set'-mode fact. Returns a (status, previous_value) tuple.
        status is one of:
          "asserted"   - fact was new, now set
          "confirmed"  - fact already had this exact value
          "overridden" - fact existed with a lower-priority value, now replaced
          "blocked"    - fact existed with an equal/higher-priority value, kept as-is
        previous_value is the value the fact held before this call (None if it
        didn't exist yet); only meaningful for "overridden" and "blocked".
        """
        existing = self._facts.get(fact)
        if existing is None:
            self._facts[fact] = FactRecord(value=value, priority=priority, source_rule_id=rule_id)
            return "asserted", None

        if existing.value == value:
            return "confirmed", existing.value

        if priority > existing.priority:
            previous = existing.value
            self._facts[fact] = FactRecord(value=value, priority=priority, source_rule_id=rule_id)
            return "overridden", previous

        return "blocked", existing.value

    def append_fact(self, fact: str, value: Any, priority: int, rule_id: str) -> str:
        """Add a value to an 'append'-mode fact. Returns 'appended' or 'duplicate'."""
        records = self._log_facts.setdefault(fact, [])
        if any(r.value == value for r in records):
            return "duplicate"
        records.append(FactRecord(value=value, priority=priority, source_rule_id=rule_id))
        return "appended"
