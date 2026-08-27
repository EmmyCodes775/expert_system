"""
Preprocessing: discretization of raw numeric sensor readings into the
categorical facts the rule base actually reasons over.

This is a deliberately separate, dumb step -- pure threshold lookups, no
inference. The rules and the engine only ever see categories
(low/medium/high, etc.), never raw numbers except days_since_last_irrigation,
which the rule base already treats as numeric (see rules.json R4/R21/R25).

Thresholds below are generic placeholder agronomic assumptions (confirmed
with the user), not sourced from a specific crop/region guideline. Adjust
these constants for a real deployment.
"""

from __future__ import annotations

from typing import Any, Dict

MOISTURE_LOW_MAX = 20      # % volumetric water content, < this => low
MOISTURE_HIGH_MIN = 50     # >= this => high (between => medium)

TEMPERATURE_LOW_MAX = 18   # deg C, < this => low
TEMPERATURE_HIGH_MIN = 30  # >= this => high (between => moderate)

HUMIDITY_LOW_MAX = 30      # % relative humidity, < this => low
HUMIDITY_HIGH_MIN = 60     # >= this => high (between => moderate)


def discretize_moisture(percent: float) -> str:
    if percent < MOISTURE_LOW_MAX:
        return "low"
    if percent < MOISTURE_HIGH_MIN:
        return "medium"
    return "high"


def discretize_temperature(celsius: float) -> str:
    if celsius < TEMPERATURE_LOW_MAX:
        return "low"
    if celsius < TEMPERATURE_HIGH_MIN:
        return "moderate"
    return "high"


def discretize_humidity(percent: float) -> str:
    if percent < HUMIDITY_LOW_MAX:
        return "low"
    if percent < HUMIDITY_HIGH_MIN:
        return "moderate"
    return "high"


# Maps a raw numeric input key to the categorical fact it feeds and the
# discretizer to use. Facts not listed here (soil_type, crop_stage,
# rain_forecast, recent_rainfall, days_since_last_irrigation) pass through
# to working memory unchanged.
_DISCRETIZERS = {
    "moisture_pct": ("moisture_level", discretize_moisture),
    "temperature_c": ("temperature", discretize_temperature),
    "humidity_pct": ("humidity", discretize_humidity),
}


def preprocess(raw_input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert a raw scenario dict into the categorical fact dict the working
    memory expects. Raw numeric keys (moisture_pct, temperature_c,
    humidity_pct) are discretized; if a scenario already supplies the
    categorical fact directly (moisture_level, temperature, humidity), that
    value is used as-is and takes precedence.
    """
    facts: Dict[str, Any] = {}

    for raw_key, (fact_name, discretizer) in _DISCRETIZERS.items():
        if raw_key in raw_input:
            facts[fact_name] = discretizer(raw_input[raw_key])

    for key, value in raw_input.items():
        if key in _DISCRETIZERS:
            continue
        facts[key] = value

    return facts
