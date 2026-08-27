"""
Explanation Facility.

Turns the raw trace produced by the inference engine into human-readable
text -- both a short "why did this happen" chain (mirroring how a MYCIN-style
system explains itself) and a full blow-by-blow report including rules that
matched but were blocked by a higher-priority conclusion.
"""

from __future__ import annotations

from typing import List

from inference_engine import TraceEntry


def _rule_number(rule_id: str) -> str:
    return rule_id.lstrip("Rr")


def narrative(trace: List[TraceEntry]) -> str:
    """
    The short causal chain, e.g.:
    "Rule 1 fired (moisture_level=low AND rain_forecast=no -> drought_risk=high),
     then Rule 10 fired (...), then Rule 16 fired (...)"
    Only rules that actually changed working memory are included.
    """
    steps = []
    for entry in trace:
        if not entry.productive:
            continue
        rule = entry.rule
        if entry.status == "overridden":
            clause = (
                f"Rule {_rule_number(rule.id)} fired, overriding "
                f"{rule.conclusion.fact} from {entry.previous_value} to {rule.conclusion.value} "
                f"({rule.condition_text()} → {rule.conclusion})"
            )
        else:
            clause = (
                f"Rule {_rule_number(rule.id)} fired "
                f"({rule.condition_text()} → {rule.conclusion})"
            )
        steps.append(clause)

    if not steps:
        return "No rules fired -- insufficient facts to reach a conclusion."

    return steps[0] if len(steps) == 1 else f"{steps[0]}, " + ", ".join(
        f"then {s}" for s in steps[1:]
    )


def full_report(trace: List[TraceEntry]) -> str:
    """Every rule that matched, including ones blocked by a higher-priority rule."""
    if not trace:
        return "No rules matched the given facts."

    lines = []
    for entry in trace:
        rule = entry.rule
        if entry.status == "asserted":
            lines.append(f"[FIRED]     {rule.id} (priority {rule.priority}): {rule} -- set.")
        elif entry.status == "appended":
            lines.append(f"[FIRED]     {rule.id} (priority {rule.priority}): {rule} -- logged.")
        elif entry.status == "overridden":
            lines.append(
                f"[FIRED]     {rule.id} (priority {rule.priority}): {rule} -- "
                f"overrode previous value '{entry.previous_value}'."
            )
        elif entry.status == "confirmed":
            lines.append(
                f"[MATCHED]   {rule.id} (priority {rule.priority}): {rule} -- "
                f"fact already held this value, no change."
            )
        elif entry.status == "blocked":
            lines.append(
                f"[BLOCKED]   {rule.id} (priority {rule.priority}): {rule} -- "
                f"a higher-or-equal priority rule already set "
                f"{rule.conclusion.fact}='{entry.previous_value}'."
            )
        elif entry.status == "duplicate":
            lines.append(
                f"[SKIPPED]   {rule.id} (priority {rule.priority}): {rule} -- "
                f"this alert was already logged."
            )
    return "\n".join(lines)


def fired_rule_ids(trace: List[TraceEntry]) -> List[str]:
    """IDs of rules that changed working memory, in firing order."""
    return [entry.rule.id for entry in trace if entry.productive]
