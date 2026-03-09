# Workflow Agent

A content creation pipeline that takes any topic and produces a polished article — fully automated across three sequential steps: research, writing, and editorial review.

## ADK Features Demonstrated

| Feature | Where |
|---|---|
| `SequentialAgent` | Runs sub-agents one by one; each step sees the full conversation history including all previous steps' output |
| Pipeline pattern | Decomposes a complex task into ordered, specialized steps |
| Context passing | The writer sees the researcher's output; the reviewer sees both |
| Mixed tool usage | Step 1 uses `google_search`; steps 2 and 3 are tool-free LLM reasoning |

## Architecture

```
root_agent  (SequentialAgent)
├── step 1: researcher   (gemini-2.5-flash + google_search) — searches the web, compiles raw findings
├── step 2: writer       (gemini-2.5-pro)                   — drafts an article from the research
└── step 3: reviewer     (gemini-2.5-pro)                   — edits and produces the final polished version
```

`gemini-2.5-flash` handles the researcher step where speed matters and search does the heavy lifting. `gemini-2.5-pro` handles writing and reviewing where output quality and reasoning depth directly affect the final result.

`SequentialAgent` is the `root_agent` itself — it orchestrates the pipeline without needing an additional orchestrator agent on top.

**How context flows between steps:**
Each sub-agent appends its output to the shared session. When `writer` runs, it automatically has `researcher`'s output in its context. When `reviewer` runs, it sees both. This is how `SequentialAgent` enables each step to build on the previous one without explicit wiring.

---

## Setup

### 1. Install dependencies

```bash
cd agents/workflow-agent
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
# Default topic
uv run python main.py run

# Custom topic
uv run python main.py run --topic "The rise of electric aviation"

# From the repo root
make workflow-agent-run
make workflow-agent-run T="The rise of electric aviation"
```

The output shows each step's contribution labeled by author (`[researcher]`, `[writer]`, `[reviewer]`).

---

## Deploying to Vertex AI Agent Engine

```bash
uv run python main.py deploy
# or
make workflow-agent-deploy
```

Save the **resource name** from the output — you need it for registration.

---

## Registering in Gemini Enterprise

```bash
uv run python main.py register --resource-name projects/.../reasoningEngines/RESOURCE_ID
# or
make workflow-agent-register RESOURCE_NAME=projects/.../reasoningEngines/RESOURCE_ID
```

Three steps run automatically: register agent → grant IAM → set sharing to ALL_USERS.

Requires `GEMINI_ENTERPRISE_APP_ID` in your `.env`.

---

## Deleting a Deployment

```bash
uv run python main.py delete --resource-name projects/.../reasoningEngines/RESOURCE_ID
# or
make workflow-agent-delete RESOURCE_NAME=projects/.../reasoningEngines/RESOURCE_ID
```

---

## Code Walkthrough

### `workflow_agent/agent.py`

Each step is a regular `Agent`. The pipeline is declared by passing them as `sub_agents` to `SequentialAgent`:

```python
from google.adk.agents import Agent, SequentialAgent
from google.adk.tools import google_search

researcher = Agent(
    model="gemini-2.5-flash",
    name="researcher",
    instruction="Search the web and compile key facts, statistics, and recent developments.",
    tools=[google_search],
)

writer = Agent(
    model="gemini-2.5-pro",
    name="writer",
    instruction="Write a clear, engaging article based on the research summary above.",
    tools=[],   # no tools — builds on researcher's output in context
)

reviewer = Agent(
    model="gemini-2.5-pro",
    name="reviewer",
    instruction="Review and improve the article draft. Output the final polished version.",
    tools=[],
)

root_agent = SequentialAgent(
    name="workflow_agent",
    description="A content pipeline that researches, writes, and polishes an article on any topic.",
    sub_agents=[researcher, writer, reviewer],
)
```

The order of `sub_agents` is the execution order. There is no routing logic — steps always run in sequence.

### When to use `SequentialAgent` vs `AgentTool`

| | `SequentialAgent` | `AgentTool` (orchestrator pattern) |
|---|---|---|
| **Execution order** | Fixed — always runs all steps in order | Dynamic — orchestrator decides which agents to call and when |
| **Step skipping** | Not supported | Orchestrator can skip steps based on context |
| **Best for** | Deterministic pipelines (always do A → B → C) | Flexible delegation (do A, then optionally B or C) |

Use `SequentialAgent` when you have a fixed pipeline where every step always runs. Use `AgentTool` (like in `research-agent`) when you need the LLM to make routing decisions.

### Extending the pipeline

To add a new step, create a new `Agent` and add it to `sub_agents`:

```python
translator = Agent(
    model="gemini-2.0-flash",
    name="translator",
    instruction="Translate the final article to German.",
    tools=[],
)

root_agent = SequentialAgent(
    name="workflow_agent",
    description="...",
    sub_agents=[researcher, writer, reviewer, translator],   # add new step here
)
```
