"""
Knowledge Base loader.

Responsible for one thing: reading a rules file (JSON) and turning it into
validated Rule objects. It knows nothing about irrigation, drought, or crops
-- it would load a rules.json for any domain the same way. Domain knowledge
lives entirely in the JSON file, not in this code.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, List

VALID_OPS = {"==", "!=", ">", "<", ">=", "<=", "in"}
VALID_MODES = {"set", "append"}


@dataclass(frozen=True)
class Condition:
    fact: str
    op: str
    value: Any

    def __str__(self) -> str:
        symbol = "IN" if self.op == "in" else self.op
        return f"{self.fact} {symbol} {self.value}"


@dataclass(frozen=True)
class Conclusion:
    fact: str
    value: Any

    def __str__(self) -> str:
        return f"{self.fact} = {self.value}"


@dataclass(frozen=True)
class Rule:
    id: str
    priority: int
    conditions: List[Condition]
    conclusion: Conclusion
    description: str
    mode: str = "set"  # "set" overwrites the fact; "append" adds to a list of facts
    tier: int | None = None

    def condition_text(self) -> str:
        return " AND ".join(str(c) for c in self.conditions)

    def __str__(self) -> str:
        return f"{self.id}: IF {self.condition_text()} THEN {self.conclusion}"


class KnowledgeBaseError(ValueError):
    pass


def _parse_condition(raw: dict) -> Condition:
    for key in ("fact", "op", "value"):
        if key not in raw:
            raise KnowledgeBaseError(f"condition missing '{key}': {raw}")
    if raw["op"] not in VALID_OPS:
        raise KnowledgeBaseError(f"unsupported operator '{raw['op']}' in condition: {raw}")
    return Condition(fact=raw["fact"], op=raw["op"], value=raw["value"])


def _parse_rule(raw: dict) -> Rule:
    for key in ("id", "priority", "conditions", "conclusion", "description"):
        if key not in raw:
            raise KnowledgeBaseError(f"rule missing '{key}': {raw}")

    mode = raw.get("mode", "set")
    if mode not in VALID_MODES:
        raise KnowledgeBaseError(f"unsupported mode '{mode}' in rule {raw['id']}")

    conditions = [_parse_condition(c) for c in raw["conditions"]]
    conclusion = Conclusion(fact=raw["conclusion"]["fact"], value=raw["conclusion"]["value"])

    return Rule(
        id=raw["id"],
        priority=int(raw["priority"]),
        conditions=conditions,
        conclusion=conclusion,
        description=raw["description"],
        mode=mode,
        tier=raw.get("tier"),
    )


def load_rules(path: str) -> List[Rule]:
    """Load and validate a rule base from a JSON file. Returns rules in file order."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_rules = data["rules"] if isinstance(data, dict) else data
    rules = [_parse_rule(r) for r in raw_rules]

    seen_ids = set()
    for rule in rules:
        if rule.id in seen_ids:
            raise KnowledgeBaseError(f"duplicate rule id: {rule.id}")
        seen_ids.add(rule.id)

    return rules
