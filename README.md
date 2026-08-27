# Intelligent Irrigation Expert System

A classic rule-based expert system (MYCIN/DENDRAL-style) for drought
detection and irrigation decisions. All intelligence comes from an explicit
knowledge base evaluated by a forward-chaining inference engine — no machine
learning, regression, or statistical prediction anywhere in the pipeline.

## Architecture

Each concern is a separate module; none of them know about the others'
internals beyond a narrow interface.

| Module | Responsibility |
|---|---|
| [rules.json](rules.json) | The knowledge base: 25 IF-THEN rules across 5 tiers, as data. Edit this to change domain knowledge — no code changes needed. |
| [knowledge_base.py](knowledge_base.py) | Loads and validates `rules.json` into `Rule`/`Condition`/`Conclusion` objects. Domain-agnostic. |
| [working_memory.py](working_memory.py) | The fact base for one scenario. Owns priority-based conflict resolution: a fact set by a higher-priority rule can't be overwritten by a lower-priority one, regardless of firing order. Initial (input) facts always outrank any rule. |
| [inference_engine.py](inference_engine.py) | Generic forward-chaining engine: repeatedly matches unfired rules against working memory and fires them until nothing new is derived. Has zero irrigation-specific logic — it would run any `rules.json`. |
| [explanation.py](explanation.py) | Turns the engine's trace into a human-readable causal narrative (`"Rule 1 fired (...), then Rule 10 fired (...)"`) and a full report including blocked/confirmed rules. |
| [preprocessing.py](preprocessing.py) | Discretizes raw numeric sensor readings (moisture %, temperature °C, humidity %) into the low/medium/high categories the rules reason over. Kept separate from the rules themselves. |
| [scenarios.py](scenarios.py) | Built-in test scenarios, including the assignment's required chaining example. |
| [cli.py](cli.py) / [main.py](main.py) | Command-line interface. |
| [app.py](app.py) | Flask API (`POST /diagnose`, `GET /rules`, `GET /scenarios`) over the same pipeline. |
| [templates/index.html](templates/index.html), [static/app.js](static/app.js), [static/style.css](static/style.css) | Web UI: pick a demo scenario or enter facts (categorical or raw sensor readings), run inference, and see the decision, the causal rule chain, log alerts, and a full trace table. Also includes a browsable knowledge-base drawer listing all 25 rules by tier. Talks to the Flask API only — no reasoning logic in the frontend. |
| [tests/test_scenarios.py](tests/test_scenarios.py) | Regression tests, including the required chain and priority-override behavior. |

## Conflict resolution

Each rule carries a numeric `priority` (mirroring its tier: 1–5). When two
rules try to set the *same* fact to *different* values:

- higher priority always wins, **regardless of which rule fired first**;
- equal priority: the first to fire keeps its value;
- a rule whose conclusion is already true is recorded as `confirmed`, not
  reapplied.

This lives in `WorkingMemory.assert_fact` — the engine itself has no idea
what a "tier" is, it just compares two integers.

## Discretization assumptions

`preprocessing.py` uses these placeholder thresholds (confirmed as generic
defaults, not tied to a specific crop/region):

- moisture %: `<20` → low, `20–50` → medium, `>50` → high
- temperature °C: `<18` → low, `18–30` → moderate, `>30` → high
- humidity %: `<30` → low, `30–60` → moderate, `>60` → high

`days_since_last_irrigation` is used as a raw number directly (rules R4,
R21, R25 compare it numerically) — it is not discretized.

## Running it

```bash
python main.py --all          # run every built-in scenario
python main.py --scenario 1   # run the required chaining example
python main.py --interactive  # enter a custom scenario's facts
python main.py                # interactive menu
```

Tests:

```bash
python -m unittest discover -s tests -v
```

Web app / API:

```bash
python app.py
```

Then open <http://localhost:5000> for the browser UI (pick a demo scenario from
the dropdown, or fill in facts by hand, and click **Run Inference**; **View
Knowledge Base** opens a drawer listing all 25 rules by tier).

The same server also exposes the JSON API directly:

```bash
curl -X POST localhost:5000/diagnose -H 'Content-Type: application/json' \
  -d '{"facts": {"moisture_level": "low", "rain_forecast": "no", "crop_stage": "flowering", "soil_type": "sandy", "temperature": "high", "humidity": "low", "recent_rainfall": "no", "days_since_last_irrigation": 6}}'
curl localhost:5000/rules
curl localhost:5000/scenarios
```

## Swapping the knowledge base

To reason about a different crop or domain: write a new rules file with the
same schema (`id`, `priority`, `conditions`, `conclusion`, `description`,
optional `mode`/`tier`) and point `RULES_PATH` in `cli.py`/`app.py` at it.
`inference_engine.py` and `working_memory.py` do not change.
