# Research Agent

Researches any topic using live web search and delivers a structured, synthesized report. Built as a multi-agent system where a root orchestrator delegates to two specialized sub-agents.

## ADK Features Demonstrated

| Feature | Where |
|---|---|
| `AgentTool` | Wraps sub-agents as callable tools for the orchestrator |
| `google_search` | Built-in ADK tool for live web search (model-native grounding) |
| Multi-agent orchestration | Root agent delegates work to specialized sub-agents |
| Single-responsibility sub-agents | Each sub-agent does one thing well |

## Architecture

```
root_agent  (gemini-2.5-pro — orchestrator)
├── AgentTool → search_agent   (gemini-2.5-flash + google_search)
└── AgentTool → analyst_agent  (gemini-2.5-flash, no tools)
```

`gemini-2.5-pro` is used for the orchestrator because it has deeper reasoning for coordinating agents and interpreting results. `gemini-2.5-flash` is used for sub-agents where speed and cost matter more than orchestration depth.

The root agent decides when to call each sub-agent. It first delegates to `search_agent` to retrieve up-to-date information from the web, then passes the findings to `analyst_agent` to synthesize a clear, structured report.

**Why split into sub-agents instead of one agent?**
Each sub-agent has a focused instruction set. `search_agent` is optimized for retrieval; `analyst_agent` is optimized for synthesis. This separation produces better results than a single agent trying to do both.

---

## Setup

### 1. Install dependencies

```bash
cd agents/research-agent
uv sync
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env`:

```env
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
STAGING_BUCKET=gs://your-staging-bucket
GEMINI_ENTERPRISE_APP_ID=your-app-id      # only needed for register
GEMINI_ENTERPRISE_ENDPOINT_LOCATION=global
```

---

## Running Locally

```bash
# Default question
uv run python main.py run

# Custom question
uv run python main.py run --question "What are the latest developments in fusion energy?"

# From the repo root
make research-agent-run
make research-agent-run Q="What are the latest developments in fusion energy?"
```

---

## Deploying to Vertex AI Agent Engine

```bash
uv run python main.py deploy
# or
make research-agent-deploy
```

Save the **resource name** from the output — you need it for registration.

---

## Registering in Gemini Enterprise

```bash
uv run python main.py register --resource-name projects/.../reasoningEngines/RESOURCE_ID
# or
make research-agent-register RESOURCE_NAME=projects/.../reasoningEngines/RESOURCE_ID
```

Three steps run automatically: register agent → grant IAM → set sharing to ALL_USERS.

Requires `GEMINI_ENTERPRISE_APP_ID` in your `.env`.

---

## Deleting a Deployment

```bash
uv run python main.py delete --resource-name projects/.../reasoningEngines/RESOURCE_ID
# or
make research-agent-delete RESOURCE_NAME=projects/.../reasoningEngines/RESOURCE_ID
```

---

## Code Walkthrough

### `research_agent/sub_agents/search_agent.py`

A focused agent with the `google_search` built-in tool:

```python
from google.adk.agents import Agent
from google.adk.tools import google_search

search_agent = Agent(
    model="gemini-2.5-flash",
    name="search_agent",
    description="Searches the web for up-to-date information on a given topic.",
    instruction="...",
    tools=[google_search],
)
```

`google_search` is a model-native grounding tool — not a Python function call. The model uses it to retrieve live search results and ground its response in real data.

### `research_agent/sub_agents/analyst_agent.py`

A tool-free agent that synthesizes raw findings into a report:

```python
analyst_agent = Agent(
    model="gemini-2.5-flash",
    name="analyst_agent",
    description="Analyzes and synthesizes research findings into a structured report.",
    instruction="...",
    tools=[],
)
```

No tools — this agent uses pure LLM reasoning to structure and distill what `search_agent` found.

### `research_agent/agent.py`

The orchestrator wraps both sub-agents using `AgentTool`:

```python
from google.adk.tools.agent_tool import AgentTool

root_agent = Agent(
    model="gemini-2.5-pro",
    name="research_agent",
    description="...",
    instruction="Use search_agent to find information, then analyst_agent to synthesize a report.",
    tools=[
        AgentTool(agent=search_agent),
        AgentTool(agent=analyst_agent),
    ],
)
```

`AgentTool` makes each sub-agent look like a regular tool to the orchestrator. The orchestrator's LLM decides when and how to call them based on their `description` field.

> **Important:** The `description` on each sub-agent is what the orchestrator's LLM reads when deciding which tool to call. Write it as a clear, one-sentence answer to "when should I use this?"
