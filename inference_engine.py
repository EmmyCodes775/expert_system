"""
Inference Engine.

Generic forward-chaining (data-driven) reasoning mechanism. It has no idea
what "drought_risk" or "irrigation_action" mean -- it only knows how to:

  1. check whether a rule's conditions hold against the current working
     memory,
  2. fire rules whose conditions hold, once each, until no new facts are
     derived, and
  3. resolve conflicts between rules that try to set the same fact to
     different values using the rule's numeric "priority" -- higher always
     wins, regardless of which rule happened to fire first.

Swap knowledge_base.load_rules(...) for a different rules.json (a different
crop, a different domain entirely) and this file does not change.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional

from knowledge_base import Condition, Rule
from working_memory import WorkingMemory

_OPS = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    ">": lambda a, b: a is not None and a > b,
    "<": lambda a, b: a is not None and a < b,
    ">=": lambda a, b: a is not None and a >= b,
    "<=": lambda a, b: a is not None and a <= b,
    "in": lambda a, b: a in b,
}


def _condition_holds(condition: Condition, wm: WorkingMemory) -> bool:
    actual = wm.get(condition.fact)
    if actual is None:
        return False
    return _OPS[condition.op](actual, condition.value)


def rule_matches(rule: Rule, wm: WorkingMemory) -> bool:
    return all(_condition_holds(c, wm) for c in rule.conditions)


@dataclass
class TraceEntry:
    rule: Rule
    status: str  # asserted | confirmed | overridden | blocked | appended | duplicate
    previous_value: Optional[Any] = None

    @property
    def productive(self) -> bool:
        """Did this firing actually change working memory (worth narrating)?"""
        return self.status in ("asserted", "overridden", "appended")


class InferenceEngine:
    """A reusable, domain-agnostic forward-chaining engine."""

    def __init__(self, rules: List[Rule]):
        self.rules = rules

    def run(self, wm: WorkingMemory) -> List[TraceEntry]:
        trace: List[TraceEntry] = []
        fired: set[str] = set()
        changed = True

        while changed:
            changed = False
            for rule in self.rules:
                if rule.id in fired:
                    continue
                if not rule_matches(rule, wm):
                    continue

                fired.add(rule.id)

                if rule.mode == "append":
                    status = wm.append_fact(
                        rule.conclusion.fact, rule.conclusion.value, rule.priority, rule.id
                    )
                    entry = TraceEntry(rule=rule, status=status)
                else:
                    status, previous = wm.assert_fact(
                        rule.conclusion.fact, rule.conclusion.value, rule.priority, rule.id
                    )
                    entry = TraceEntry(rule=rule, status=status, previous_value=previous)

                trace.append(entry)
                if entry.productive:
                    changed = True

        return trace
