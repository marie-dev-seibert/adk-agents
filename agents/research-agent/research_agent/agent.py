"""
Research Agent: Multi-agent orchestration with web search

Architecture:
  root_agent (orchestrator)
  ├── search_agent  — web search via google_search built-in tool
  └── analyst_agent — synthesizes findings into a structured report

ADK features demonstrated:
  - AgentTool: wrapping sub-agents as callable tools for the orchestrator
  - google_search: built-in model-native grounding tool
  - Multi-agent orchestration: root agent delegates to specialized sub-agents
  - Sub-agent design: each agent has a single, focused responsibility
"""

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

from research_agent.sub_agents.search_agent import search_agent
from research_agent.sub_agents.analyst_agent import analyst_agent


root_agent = Agent(
    model="gemini-2.5-pro",
    name="research_agent",
    description=(
        "A research agent that searches the web and produces structured reports. "
        "Use it to get well-researched, synthesized answers on any topic."
    ),
    instruction=(
        "You are a research coordinator. For every user question or topic:\n\n"
        "1. Use the search_agent to find up-to-date information from the web.\n"
        "2. Pass the search results to the analyst_agent to synthesize a clear report.\n"
        "3. Present the final report to the user.\n\n"
        "Always delegate: do not answer from your own knowledge — "
        "use your sub-agents to ensure accuracy and recency."
    ),
    tools=[
        AgentTool(agent=search_agent),
        AgentTool(agent=analyst_agent),
    ],
)
