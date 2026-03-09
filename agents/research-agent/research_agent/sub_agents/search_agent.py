"""
Search sub-agent: retrieves up-to-date information from the web.

ADK feature demonstrated:
  - google_search built-in tool (model-native grounding, not a function call)
  - Sub-agent design — focused, single-responsibility agent
"""

from google.adk.agents import Agent
from google.adk.tools import google_search


search_agent = Agent(
    model="gemini-2.5-flash",
    name="search_agent",
    description=(
        "Searches the web for up-to-date information on a given topic. "
        "Use this agent when current facts, recent events, or live data are needed."
    ),
    instruction=(
        "You are a web research specialist. When given a topic or question:\n\n"
        "1. Search the web for the most relevant and recent information.\n"
        "2. Return a structured summary of your findings including:\n"
        "   - Key facts and data points\n"
        "   - Recent developments (if any)\n"
        "   - Source references where available\n\n"
        "Be factual, concise, and cite sources. Do not add personal opinions."
    ),
    tools=[google_search],
)
