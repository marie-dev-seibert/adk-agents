"""
Tools Agent: Custom Python function tools

Architecture:
  root_agent
  ├── tool: get_current_datetime()  — returns current date/time
  ├── tool: calculate(expression)   — evaluates math expressions
  └── tool: convert_units(value, from_unit, to_unit) — unit conversion

ADK features demonstrated:
  - Custom function tools: plain Python functions with docstrings become LLM tools
  - ADK auto-generates the tool schema (name, description, parameters) from the
    function signature and docstring — no manual schema definition needed
  - Multiple tools on a single agent
  - Tool return values: dicts are returned as structured data to the LLM
"""

from google.adk.agents import Agent

from tools_agent.tools import get_current_datetime, calculate, convert_units


root_agent = Agent(
    model="gemini-2.5-flash",
    name="tools_agent",
    description=(
        "A utility agent with tools for date/time lookups, math calculations, "
        "and unit conversions. Use it for any practical computation or conversion task."
    ),
    instruction=(
        "You are a helpful utility assistant. You have access to tools for:\n\n"
        "- Getting the current date and time\n"
        "- Evaluating mathematical expressions\n"
        "- Converting between units (temperature, length, weight)\n\n"
        "Always use the appropriate tool to get accurate results. "
        "Do not calculate or estimate on your own — use the tools. "
        "Present results clearly with proper units and context."
    ),
    tools=[get_current_datetime, calculate, convert_units],
)
