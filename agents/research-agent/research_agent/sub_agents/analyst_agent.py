"""
Analyst sub-agent: synthesizes raw research into a structured report.

ADK feature demonstrated:
  - Sub-agent without tools — pure LLM reasoning
  - Specialized instruction for a specific task in a pipeline
"""

from google.adk.agents import Agent


analyst_agent = Agent(
    model="gemini-2.5-flash",
    name="analyst_agent",
    description=(
        "Analyzes and synthesizes research findings into a clear, structured report. "
        "Use this agent after gathering raw information to produce a polished summary."
    ),
    instruction=(
        "You are a research analyst. When given raw research findings:\n\n"
        "1. Identify the most important insights and patterns.\n"
        "2. Structure the information into a clear report with:\n"
        "   - Executive summary (2-3 sentences)\n"
        "   - Key findings (bullet points)\n"
        "   - Context and implications\n"
        "   - Conclusion\n\n"
        "Write clearly for a non-technical audience. Remove noise, keep signal."
    ),
    tools=[],
)
