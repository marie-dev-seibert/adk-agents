"""
Custom tools for the tools-agent.

ADK feature demonstrated:
  - Custom Python function tools: any function with a docstring becomes a tool
  - ADK uses the function signature + docstring to generate the tool schema for the LLM
  - Tools can return dicts, strings, or any JSON-serializable value
  - Tools can call external APIs, databases, or perform any Python logic
"""

import datetime
import math


def get_current_datetime() -> dict:
    """
    Returns the current date and time.

    Use this tool when the user asks about the current time, date, day of the week,
    or any time-sensitive question.

    Returns:
        A dict with keys: date (YYYY-MM-DD), time (HH:MM:SS), weekday, timezone.
    """
    now = datetime.datetime.now()
    return {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "weekday": now.strftime("%A"),
        "timezone": "local",
    }


def calculate(expression: str) -> dict:
    """
    Evaluates a mathematical expression and returns the result.

    Supports standard arithmetic (+, -, *, /), exponentiation (**),
    modulo (%), and common math functions: sqrt, sin, cos, tan, log, pi, e.

    Args:
        expression: The mathematical expression to evaluate, e.g. "sqrt(144) + 2**8".

    Returns:
        A dict with keys: expression (the input), result (the numeric result),
        or error (if the expression is invalid).
    """
    allowed_names = {
        "sqrt": math.sqrt,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "log": math.log,
        "log10": math.log10,
        "abs": abs,
        "round": round,
        "pi": math.pi,
        "e": math.e,
    }
    try:
        result = eval(expression, {"__builtins__": {}}, allowed_names)  # noqa: S307
        return {"expression": expression, "result": result}
    except Exception as exc:
        return {"expression": expression, "error": str(exc)}


def convert_units(value: float, from_unit: str, to_unit: str) -> dict:
    """
    Converts a value between common units of measurement.

    Supported categories:
      - Temperature: celsius, fahrenheit, kelvin
      - Length: meters, kilometers, miles, feet, inches, centimeters
      - Weight: kilograms, pounds, grams, ounces

    Args:
        value: The numeric value to convert.
        from_unit: The source unit (e.g. "celsius", "kilometers", "pounds").
        to_unit: The target unit (e.g. "fahrenheit", "miles", "kilograms").

    Returns:
        A dict with keys: value, from_unit, to_unit, result, or error if unsupported.
    """
    conversions: dict[tuple[str, str], float] = {
        # Length (to meters as base)
        ("kilometers", "meters"): 1000,
        ("meters", "kilometers"): 0.001,
        ("miles", "meters"): 1609.344,
        ("meters", "miles"): 1 / 1609.344,
        ("feet", "meters"): 0.3048,
        ("meters", "feet"): 1 / 0.3048,
        ("inches", "centimeters"): 2.54,
        ("centimeters", "inches"): 1 / 2.54,
        ("kilometers", "miles"): 0.621371,
        ("miles", "kilometers"): 1.60934,
        # Weight
        ("kilograms", "pounds"): 2.20462,
        ("pounds", "kilograms"): 1 / 2.20462,
        ("grams", "kilograms"): 0.001,
        ("kilograms", "grams"): 1000,
        ("ounces", "grams"): 28.3495,
        ("grams", "ounces"): 1 / 28.3495,
    }

    from_unit = from_unit.lower().strip()
    to_unit = to_unit.lower().strip()

    # Temperature requires formula, not a multiplier
    if from_unit == "celsius" and to_unit == "fahrenheit":
        result = value * 9 / 5 + 32
    elif from_unit == "fahrenheit" and to_unit == "celsius":
        result = (value - 32) * 5 / 9
    elif from_unit == "celsius" and to_unit == "kelvin":
        result = value + 273.15
    elif from_unit == "kelvin" and to_unit == "celsius":
        result = value - 273.15
    elif (from_unit, to_unit) in conversions:
        result = value * conversions[(from_unit, to_unit)]
    else:
        return {
            "value": value,
            "from_unit": from_unit,
            "to_unit": to_unit,
            "error": f"Conversion from '{from_unit}' to '{to_unit}' is not supported.",
        }

    return {"value": value, "from_unit": from_unit, "to_unit": to_unit, "result": round(result, 6)}
