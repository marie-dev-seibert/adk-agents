"""
Workflow Agent: Sequential pipeline using SequentialAgent

Architecture:
  root_agent (SequentialAgent — runs steps in order, each step sees previous output)
  ├── step 1: researcher  — searches the web for information on the topic
  ├── step 2: writer      — drafts a structured article from the research
  └── step 3: reviewer    — critiques and improves the draft

ADK features demonstrated:
  - SequentialAgent: runs sub_agents one by one; each agent receives the full
    conversation history so later steps can build on earlier results
  - Pipeline pattern: decompose a complex task into ordered, specialized steps
  - google_search in step 1 for grounded research
  - No tools in steps 2 and 3 — pure LLM transformation of prior context

How SequentialAgent works:
  - Each sub_agent runs in sequence and appends its output to the shared session.
  - Step 2 (writer) automatically sees step 1's (researcher's) output in context.
  - Step 3 (reviewer) sees both step 1 and step 2 outputs.
  - The SequentialAgent itself is the root_agent — it IS the deployable agent.
"""

from google.adk.agents import Agent, SequentialAgent
from google.adk.tools import google_search


researcher = Agent(
    model="gemini-2.5-flash",
    name="researcher",
    description="Searches the web and compiles raw research on the given topic.",
    instruction=(
        "You are a researcher. Given a topic:\n"
        "1. Search the web for relevant, up-to-date information.\n"
        "2. Compile key facts, statistics, and recent developments.\n"
        "3. Output a structured research summary with bullet points.\n"
        "Be thorough and factual. Include source references where possible."
    ),
    tools=[google_search],
)

writer = Agent(
    model="gemini-2.5-pro",
    name="writer",
    description="Drafts a well-structured article based on research findings.",
    instruction=(
        "You are a professional writer. Based on the research summary provided earlier:\n"
        "1. Write a clear, engaging article (3-5 paragraphs).\n"
        "2. Include: an introduction, key points with context, and a conclusion.\n"
        "3. Write for a general audience — clear, no jargon.\n"
        "Do not search for new information — work only with what was already researched."
    ),
    tools=[],
)

reviewer = Agent(
    model="gemini-2.5-pro",
    name="reviewer",
    description="Reviews and improves the drafted article.",
    instruction=(
        "You are an editor. Given the article draft above:\n"
        "1. Identify any factual gaps, unclear passages, or structural issues.\n"
        "2. Produce a final, polished version of the article.\n"
        "3. Add a brief 'Editor's note' at the end summarizing what you improved.\n"
        "Output the complete final article, not just the changes."
    ),
    tools=[],
)


root_agent = SequentialAgent(
    name="workflow_agent",
    description=(
        "A content pipeline that researches a topic, drafts an article, and "
        "produces a polished final version — all in one sequential workflow."
    ),
    sub_agents=[researcher, writer, reviewer],
)
