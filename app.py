"""
Optional Flask wrapper around the same knowledge_base / working_memory /
inference_engine / explanation pipeline the CLI uses. No reasoning logic
lives here -- this file only translates HTTP <-> the existing components.

Run:  python app.py
  GET  /                             -> browser UI (templates/index.html)
  POST /diagnose  {"facts": {...}}   -> decision + explanation trace
  GET  /rules                        -> the loaded rule base
  GET  /scenarios                    -> built-in demo scenarios (for the UI's quick-load buttons)
"""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request

import explanation
from inference_engine import InferenceEngine
from knowledge_base import load_rules
from preprocessing import preprocess
from scenarios import SCENARIOS
from working_memory import WorkingMemory

RULES_PATH = "rules.json"

app = Flask(__name__)
RULES = load_rules(RULES_PATH)


def _rule_to_dict(rule) -> dict:
    return {
        "id": rule.id,
        "tier": rule.tier,
        "priority": rule.priority,
        "mode": rule.mode,
        "conditions": [{"fact": c.fact, "op": c.op, "value": c.value} for c in rule.conditions],
        "conclusion": {"fact": rule.conclusion.fact, "value": rule.conclusion.value},
        "description": rule.description,
    }


def _trace_to_dict(entry) -> dict:
    rule = entry.rule
    return {
        "rule_id": rule.id,
        "tier": rule.tier,
        "priority": rule.priority,
        "status": entry.status,
        "previous_value": entry.previous_value,
        "condition_text": rule.condition_text(),
        "conclusion": {"fact": rule.conclusion.fact, "value": rule.conclusion.value},
        "description": rule.description,
        "productive": entry.productive,
    }


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/rules")
def get_rules():
    return jsonify({"rules": [_rule_to_dict(r) for r in RULES]})


@app.get("/scenarios")
def get_scenarios():
    return jsonify({
        "scenarios": [
            {"name": s["name"], "facts": s["facts"]} for s in SCENARIOS
        ]
    })


@app.post("/diagnose")
def diagnose():
    body = request.get_json(silent=True) or {}
    raw_facts = body.get("facts")
    if not isinstance(raw_facts, dict) or not raw_facts:
        return jsonify({"error": "expected JSON body: {\"facts\": {...}}"}), 400

    facts = preprocess(raw_facts)
    wm = WorkingMemory(facts)
    engine = InferenceEngine(RULES)
    trace = engine.run(wm)

    return jsonify({
        "raw_facts": raw_facts,
        "input_facts": facts,
        "final_facts": wm.snapshot(),
        "explanation": explanation.narrative(trace),
        "trace": [_trace_to_dict(e) for e in trace],
    })


if __name__ == "__main__":
    import os

    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)
