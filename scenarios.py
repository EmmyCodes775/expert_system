"""
Predefined test scenarios for the irrigation expert system. Each scenario is
raw input (may mix categorical facts and raw numeric readings -- preprocess()
in preprocessing.py sorts that out) plus, where useful, the expected outcome
for regression testing.

These exist purely as demonstration/test data -- they carry no logic.
"""

SCENARIOS = [
    {
        "name": "Required chaining example: sandy soil, flowering, dry with no rain",
        "facts": {
            "moisture_level": "low",
            "rain_forecast": "no",
            "crop_stage": "flowering",
            "soil_type": "sandy",
            "temperature": "high",
            "humidity": "low",
            "recent_rainfall": "no",
            "days_since_last_irrigation": 6,
        },
        # All rules whose conditions are satisfied (R9 also matches, but its
        # conclusion drought_risk=high is already true, so it "confirms"
        # rather than changes anything -- it still fires, just isn't part of
        # the causal chain that changed the outcome).
        "expect_matched": ["R1", "R9", "R10", "R16", "R24", "R25"],
        # The specific chain the assignment requires: R1 -> R10 -> R16.
        "expect_chain": ["R1", "R10", "R16"],
        "expect_facts": {
            "drought_risk": "high",
            "irrigation_urgency": "critical",
            "irrigation_action": "full_cycle_split",
        },
    },
    {
        "name": "Tier 4 override: clay soil forces a full cycle to split",
        "facts": {
            "moisture_level": "low",
            "rain_forecast": "no",
            "crop_stage": "seedling",
            "soil_type": "clay",
            "temperature": "moderate",
            "humidity": "moderate",
            "recent_rainfall": "no",
            "days_since_last_irrigation": 4,
        },
        "expect_facts": {
            "drought_risk": "high",
            "irrigation_urgency": "critical",
            "irrigation_action": "full_cycle_split",  # R17 sets full_cycle, R23 overrides it
        },
    },
    {
        "name": "Tier 4 override: rain forecast cancels a low-urgency irrigation",
        "facts": {
            "moisture_level": "low",
            "rain_forecast": "yes",
            "crop_stage": "vegetative",
            "soil_type": "loamy",
            "temperature": "moderate",
            "humidity": "moderate",
            "recent_rainfall": "no",
            "days_since_last_irrigation": 2,
        },
        "expect_facts": {
            "drought_risk": "medium",
            "irrigation_urgency": "low",
            "irrigation_action": "skip",  # R19 sets light_cycle, R22 overrides it to skip
        },
    },
    {
        "name": "Recent rainfall + watered yesterday: skip regardless of urgency chain",
        "facts": {
            "moisture_level": "high",
            "rain_forecast": "no",
            "crop_stage": "maturity",
            "soil_type": "loamy",
            "temperature": "moderate",
            "humidity": "moderate",
            "recent_rainfall": "yes",
            "days_since_last_irrigation": 0,
        },
        "expect_facts": {
            "drought_risk": "low",
            "irrigation_urgency": "none",
            "irrigation_action": "skip",
        },
    },
    {
        "name": "Raw sensor readings requiring preprocessing/discretization",
        "facts": {
            "moisture_pct": 12,
            "temperature_c": 34,
            "humidity_pct": 18,
            "rain_forecast": "no",
            "crop_stage": "flowering",
            "soil_type": "sandy",
            "recent_rainfall": "no",
            "days_since_last_irrigation": 7,
        },
        "expect_facts": {
            "drought_risk": "high",
            "irrigation_urgency": "critical",
            "irrigation_action": "full_cycle_split",
        },
    },
]
