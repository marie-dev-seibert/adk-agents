# ADK Agent Examples

A collection of example agents built with [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/). Each agent is self-contained, deployable to **Vertex AI Agent Engine**, and connectable to **Gemini Enterprise**.

Use this repository as a reference and starting point when building your own ADK agents.

---

## What is ADK?

The Agent Development Kit (ADK) is Google's open-source framework for building AI agents backed by Gemini models. An agent can answer questions, call tools, delegate to sub-agents, and run as a managed service on Vertex AI Agent Engine — making it accessible to users directly inside Gemini Enterprise.

The full deployment flow is:

```
1. Build & test locally   →   uv run python main.py run
2. Deploy to Agent Engine →   uv run python main.py deploy
3. Register in Gemini Enterprise → uv run python main.py register --resource-name ...
```

---

## Agents

| Agent | What it demonstrates | Model |
|---|---|---|
| [image-agent](agents/image-agent/) | Native image generation, `response_modalities`, `generate_content_config` | `gemini-2.5-flash-image` |
| [research-agent](agents/research-agent/) | Multi-agent orchestration, `AgentTool`, `google_search` sub-agent | `gemini-2.5-pro` (orchestrator) + `gemini-2.5-flash` (sub-agents) |
| [tools-agent](agents/tools-agent/) | Custom Python function tools, docstring-driven tool schema | `gemini-2.5-flash` |
| [workflow-agent](agents/workflow-agent/) | `SequentialAgent` pipeline: research → write → review | `gemini-2.5-flash` (researcher) + `gemini-2.5-pro` (writer, reviewer) |

---

## Project Structure

```
adk-demo-agent/
├── Makefile                        # Task runner — all commands for all agents
├── .env.example                    # Shared env vars reference
├── docs/                           # ADK + Gemini Enterprise reference documentation
│   ├── README.md
│   ├── adk-overview.md
│   ├── adk-agents.md
│   ├── adk-deployment.md
│   ├── adk-multi-agent-best-practices.md
│   ├── gemini-enterprise.md
│   ├── gemini-enterprise-agents.md
│   └── adk-gemini-enterprise-integration.md
└── agents/
    ├── image-agent/                # Native image generation
    ├── research-agent/             # Multi-agent with web search
    ├── tools-agent/                # Custom function tools
    └── workflow-agent/             # Sequential pipeline
```

Each agent follows the same layout:

```
agents/<name>/
├── pyproject.toml          # Dependencies (uv)
├── .env.example            # Required environment variables
├── main.py                 # CLI: run / deploy / delete / register
├── README.md               # Agent-specific documentation
└── <name>_agent/           # Python package deployed to Agent Engine
    ├── __init__.py
    └── agent.py            # Agent definition (root_agent)
```

---

## Prerequisites

- **Python 3.11+**
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)** — Python package manager
- **[Google Cloud CLI](https://cloud.google.com/sdk/docs/install)** — authenticated with your project
- A **Google Cloud project** with billing enabled and the following APIs active:
  - Vertex AI API (`aiplatform.googleapis.com`)
  - Discovery Engine API (`discoveryengine.googleapis.com`)
  - Cloud Resource Manager API (`cloudresourcemanager.googleapis.com`)

---

## Setup

### 1. Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Install dependencies

Install all agents at once:

```bash
make install
```

Or install a single agent:

```bash
cd agents/image-agent && uv sync
```

### 3. Authenticate with Google Cloud

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud auth application-default login
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

### 4. Configure environment variables

Each agent has its own `.env.example`. Copy it and fill in your values:

```bash
cp agents/image-agent/.env.example agents/image-agent/.env
# edit agents/image-agent/.env
```

---

## Full Workflow

### Run locally

Test the agent on your machine before deploying:

```bash
make image-agent-run
make image-agent-run Q="What is the Milky Way?"
```

### Deploy to Vertex AI Agent Engine

Packages the agent and uploads it to Google Cloud. Takes a few minutes.

```bash
make image-agent-deploy
```

The output includes the **resource name** — save it:

```
Resource name: projects/PROJECT_NUMBER/locations/us-central1/reasoningEngines/RESOURCE_ID
```

### Register in Gemini Enterprise

Makes the agent available to users in the Gemini Enterprise Agent Gallery. Runs 3 steps automatically: registers the agent, grants IAM permissions, and sets sharing to all users.

```bash
make image-agent-register RESOURCE_NAME=projects/.../locations/.../reasoningEngines/...
```

Requires `GEMINI_ENTERPRISE_APP_ID` to be set in the agent's `.env`.

### Delete a deployment

```bash
make image-agent-delete RESOURCE_NAME=projects/.../locations/.../reasoningEngines/...
```

The same commands work for all agents — replace `image-agent` with `research-agent`, `tools-agent`, or `workflow-agent`.

---

## Makefile Reference

```bash
make help                   # Show all available commands

make install                # Install dependencies for all agents

# Per-agent commands (replace <agent> with image-agent, research-agent, tools-agent, workflow-agent)
make <agent>-run            # Run locally with default input
make <agent>-run Q="..."    # Run locally with custom question (use T="..." for workflow-agent)
make <agent>-deploy         # Deploy to Vertex AI Agent Engine
make <agent>-register RESOURCE_NAME=...   # Register in Gemini Enterprise
make <agent>-delete RESOURCE_NAME=...     # Delete a deployment
```

---

## Creating a New Agent

Follow these steps to add a new agent alongside the existing ones.

### 1. Copy an existing agent as a base

The `tools-agent` is the simplest starting point for a standard agent. The `research-agent` is the best base if you need sub-agents.

```bash
cp -r agents/tools-agent agents/my-agent
```

### 2. Rename the Python package

```bash
mv agents/my-agent/tools_agent agents/my-agent/my_agent
```

### 3. Update `pyproject.toml`

```toml
[project]
name = "my-agent"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "google-cloud-aiplatform[agent_engines,adk]>=1.112",
    "cloudpickle>=3.0",
    "pydantic>=2.0",
]

[tool.setuptools.packages.find]
include = ["my_agent*"]         # must match your package folder name
```

### 4. Define your agent in `my_agent/agent.py`

```python
from google.adk.agents import Agent

root_agent = Agent(
    model="gemini-2.0-flash",
    name="my_agent",
    description=(
        # One sentence — the LLM reads this to decide when to invoke your agent in Gemini Enterprise
        "A short, precise description of what this agent does and when to use it."
    ),
    instruction=(
        # Detailed instructions for the agent's behavior
        "You are a helpful assistant that..."
    ),
    tools=[],   # add custom tools or AgentTool(agent=...) for sub-agents
)
```

### 5. Update `__init__.py`

```python
from my_agent.agent import root_agent

__all__ = ["root_agent"]
```

### 6. Update the imports in `main.py`

Replace the import at the top:

```python
from my_agent.agent import root_agent   # was: from tools_agent.agent import root_agent
```

And update `extra_packages` in the `deploy()` function:

```python
"extra_packages": ["./my_agent"],       # was: ["./tools_agent"]
```

### 7. Install and test

```bash
cd agents/my-agent && uv sync
uv run python main.py run
```

### 8. Add Makefile targets

Add to the root `Makefile`:

```makefile
my-agent-run:
    cd agents/my-agent && uv run python main.py run $(if $(Q),--question "$(Q)",)

my-agent-deploy:
    cd agents/my-agent && uv run python main.py deploy

my-agent-register:
    @test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required." && exit 1)
    cd agents/my-agent && uv run python main.py register --resource-name "$(RESOURCE_NAME)"

my-agent-delete:
    @test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required." && exit 1)
    cd agents/my-agent && uv run python main.py delete --resource-name "$(RESOURCE_NAME)"
```

Also add the targets to the `.PHONY` declaration at the top of the Makefile.

---

## Key ADK Concepts

| Concept | Description |
|---|---|
| `Agent` | Core LLM-backed agent class |
| `AgentTool` | Wraps an `Agent` so it can be called as a tool by a parent agent |
| `SequentialAgent` | Runs sub-agents one by one; each step sees the previous step's output |
| `ParallelAgent` | Runs sub-agents concurrently and merges results |
| `google_search` | Built-in ADK tool for live web search (model-native grounding) |
| `generate_content_config` | Controls response modalities, temperature, and other generation settings |
| `AdkApp` | Vertex AI wrapper used for local streaming and deployment |

---

## Further Reading

- [docs/adk-overview.md](docs/adk-overview.md) — ADK concepts and architecture
- [docs/adk-agents.md](docs/adk-agents.md) — Building agents and tools
- [docs/adk-multi-agent-best-practices.md](docs/adk-multi-agent-best-practices.md) — Multi-agent patterns and limitations
- [docs/adk-deployment.md](docs/adk-deployment.md) — Deploying to Vertex AI Agent Engine
- [docs/gemini-enterprise.md](docs/gemini-enterprise.md) — Gemini Enterprise overview
- [docs/adk-gemini-enterprise-integration.md](docs/adk-gemini-enterprise-integration.md) — Full Gemini Enterprise integration reference
