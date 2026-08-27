"""
Command-line interface for the irrigation expert system.

Wires the four other components together:
  knowledge_base  -- loads rules.json
  preprocessing   -- discretizes any raw numeric input
  working_memory  -- holds the scenario's facts
  inference_engine -- forward-chains over them
  explanation     -- narrates the result

Usage:
  python cli.py                  interactive menu
  python cli.py --scenario 1     run built-in scenario #1 (1-indexed)
  python cli.py --all            run every built-in scenario
  python cli.py --interactive    prompt for facts one at a time
"""

from __future__ import annotations

import argparse
import sys

import explanation
from inference_engine import InferenceEngine
from knowledge_base import load_rules
from preprocessing import preprocess
from scenarios import SCENARIOS
from working_memory import WorkingMemory

RULES_PATH = "rules.json"

FACT_PROMPTS = [
    ("soil_type", ["sandy", "loamy", "clay"]),
    ("crop_stage", ["seedling", "vegetative", "flowering", "maturity"]),
    ("moisture_level", ["low", "medium", "high"]),
    ("temperature", ["low", "moderate", "high"]),
    ("humidity", ["low", "moderate", "high"]),
    ("rain_forecast", ["yes", "no"]),
    ("recent_rainfall", ["yes", "no"]),
    ("days_since_last_irrigation", None),  # numeric, no fixed choices
]


def run_scenario(rules, raw_facts: dict, label: str = "") -> None:
    facts = preprocess(raw_facts)
    wm = WorkingMemory(facts)
    engine = InferenceEngine(rules)
    trace = engine.run(wm)

    if label:
        print(f"\n=== {label} ===")
    print("Input facts:", facts)
    print("\nExplanation:")
    print(explanation.narrative(trace))
    print("\nFull rule trace:")
    print(explanation.full_report(trace))
    print("\nFinal working memory:")
    for fact, value in wm.snapshot().items():
        print(f"  {fact} = {value}")


def run_builtin_scenarios(rules, indices=None) -> None:
    chosen = SCENARIOS if indices is None else [SCENARIOS[i - 1] for i in indices]
    for scenario in chosen:
        run_scenario(rules, scenario["facts"], label=scenario["name"])


def prompt_for_facts() -> dict:
    print("Enter facts for a new scenario (numbers where noted).\n")
    facts = {}
    for fact_name, choices in FACT_PROMPTS:
        if choices:
            prompt = f"{fact_name} [{'/'.join(choices)}]: "
        else:
            prompt = f"{fact_name} (integer): "
        while True:
            raw = input(prompt).strip()
            if not raw:
                print("  (skipped -- fact left unknown)")
                break
            if choices and raw not in choices:
                print(f"  Please enter one of: {', '.join(choices)}")
                continue
            if choices is None:
                try:
                    raw = int(raw)
                except ValueError:
                    print("  Please enter a whole number.")
                    continue
            facts[fact_name] = raw
            break
    return facts


def interactive_menu(rules) -> None:
    while True:
        print("\nIntelligent Irrigation Expert System")
        print("1) Run a built-in test scenario")
        print("2) Run all built-in test scenarios")
        print("3) Enter a custom scenario")
        print("4) List loaded rules")
        print("5) Quit")
        choice = input("> ").strip()

        if choice == "1":
            for i, s in enumerate(SCENARIOS, start=1):
                print(f"  {i}) {s['name']}")
            try:
                idx = int(input("Scenario number: ").strip())
                run_builtin_scenarios(rules, indices=[idx])
            except (ValueError, IndexError):
                print("Invalid scenario number.")
        elif choice == "2":
            run_builtin_scenarios(rules)
        elif choice == "3":
            facts = prompt_for_facts()
            run_scenario(rules, facts, label="Custom scenario")
        elif choice == "4":
            for rule in rules:
                print(f"  {rule}")
        elif choice == "5":
            break
        else:
            print("Unrecognized choice.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Intelligent Irrigation Expert System")
    parser.add_argument("--scenario", type=int, help="Run one built-in scenario by number (1-indexed)")
    parser.add_argument("--all", action="store_true", help="Run every built-in scenario")
    parser.add_argument("--interactive", action="store_true", help="Prompt for a custom scenario's facts")
    args = parser.parse_args()

    rules = load_rules(RULES_PATH)

    if args.scenario:
        run_builtin_scenarios(rules, indices=[args.scenario])
    elif args.all:
        run_builtin_scenarios(rules)
    elif args.interactive:
        facts = prompt_for_facts()
        run_scenario(rules, facts, label="Custom scenario")
    else:
        interactive_menu(rules)


if __name__ == "__main__":
    sys.exit(main())
