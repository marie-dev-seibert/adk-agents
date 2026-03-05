# ADK Demo Agent

A demo agent built with [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/) and deployed on Vertex AI Agent Engine. The agent answers questions using its built-in knowledge and generates an image natively — both delivered in a single response to Gemini Enterprise.

## Architecture

```
root_agent  (gemini-2.0-flash-preview-image-generation)
└── (no tools — image generation and search tools are mutually exclusive in this model)
```

The agent uses `gemini-2.0-flash-preview-image-generation` with `response_modalities=["IMAGE", "TEXT"]` to produce both a text explanation and a generated image in a single response. Gemini Enterprise renders the `inline_data` image natively.

> **Model limitation:** `gemini-2.0-flash-preview-image-generation` does not support `google_search` or any other tools when image generation is enabled (API returns `INVALID_ARGUMENT: Factuality is not supported for image response`). The model relies on its training knowledge instead.

---

## Prerequisites

- Python 3.11+
- A Google Cloud project with billing enabled
- [Google Cloud CLI (`gcloud`)](https://cloud.google.com/sdk/docs/install) installed and authenticated
- The following APIs enabled in your project:
  - Vertex AI API (`aiplatform.googleapis.com`)
  - Discovery Engine API (`discoveryengine.googleapis.com`)
  - Cloud Resource Manager API (`cloudresourcemanager.googleapis.com`)

---

## Project Structure

```
.
├── demo_agent/
│   ├── __init__.py        # Package init
│   └── agent.py           # Agent definition
├── docs/                  # Background documentation
│   ├── README.md          # Docs index
│   ├── adk-overview.md
│   ├── adk-agents.md
│   ├── adk-deployment.md
│   ├── gemini-enterprise.md
│   ├── gemini-enterprise-agents.md
│   └── adk-gemini-enterprise-integration.md
├── main.py                # CLI for local testing and deployment
├── pyproject.toml         # Makes demo_agent installable (required for deployment)
├── requirements.txt       # Python dependencies
└── .env.example           # Environment variable reference
```

---

## Setup

### 1. Clone and create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate   # fish: source .venv/bin/activate.fish
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your values:

```env
# Required: your Google Cloud project ID
GOOGLE_CLOUD_PROJECT=your-project-id

# Must be us-central1 — gemini-2.0-flash-preview-image-generation is only available there
GOOGLE_CLOUD_LOCATION=us-central1

# Cloud Storage bucket for deployment staging (e.g. gs://my-bucket)
STAGING_BUCKET=gs://your-staging-bucket

# Local directory where generated images are saved during local testing
IMAGE_OUTPUT_DIR=./output
```

Load the variables before running:

```bash
source .env        # bash/zsh
# or
export (cat .env | xargs)   # fish alternative: use set -x manually
```

### 3. Authenticate with Google Cloud

```bash
gcloud auth login
gcloud config set project your-project-id
gcloud auth application-default login
gcloud auth application-default set-quota-project your-project-id
```

---

## Running Locally

```bash
# Default question
python main.py run

# Custom question
python main.py run --question "What is the James Webb Space Telescope?"
```

The agent will:
1. Answer the question using its built-in knowledge
2. Generate an image saved to `./output/`
3. Print the combined response

> **Region note:** `gemini-2.0-flash-preview-image-generation` is only available in `us-central1`. Make sure `GOOGLE_CLOUD_LOCATION=us-central1` is set (or it will fall back automatically).

---

## Deployment to Vertex AI Agent Engine

### 1. Create a staging bucket (if you don't have one)

```bash
gcloud storage buckets create gs://your-staging-bucket \
  --location=europe-west1 \
  --project=your-project-id
```

### 2. Deploy

```bash
python main.py deploy
```

This packages `demo_agent`, uploads it to the staging bucket, and creates a Reasoning Engine on Vertex AI. When done it prints:

```
Resource name : projects/PROJECT_NUMBER/locations/LOCATION/reasoningEngines/RESOURCE_ID
Gemini Enterprise registration URL:
  https://LOCATION-aiplatform.googleapis.com/v1/projects/.../reasoningEngines/RESOURCE_ID
```

Save the **resource name** — you'll need it to register in Gemini Enterprise or to delete the deployment later.

### 3. Delete a deployment

```bash
python main.py delete --resource-name projects/.../locations/.../reasoningEngines/...
```

---

## Connecting to Gemini Enterprise

> Full reference: [docs/adk-gemini-enterprise-integration.md](docs/adk-gemini-enterprise-integration.md)

### Prerequisites

- IAM role **Discovery Engine Admin** on your project
- An existing Gemini Enterprise app
- The agent deployed on Vertex AI Agent Engine (step above)

### Step 1 — Register the agent

```bash
curl -X POST \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  -H "x-goog-user-project: PROJECT_ID" \
  "https://global-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_ID/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents" \
  -d '{
    "displayName": "Demo Agent",
    "description": "Answers questions by combining web research with a generated image. Use this agent when users ask about any topic and want both factual information and a visual illustration.",
    "adk_agent_definition": {
      "provisioned_reasoning_engine": {
        "reasoning_engine": "projects/PROJECT_NUMBER/locations/LOCATION/reasoningEngines/RESOURCE_ID"
      }
    }
  }'
```

Note the `name` field in the response — it contains the `AGENT_ID` you need in the next step.

### Step 2 — Grant IAM permissions (required)

Gemini Enterprise's service account needs permission to invoke the Agent Engine:

```bash
# Find the Discovery Engine service account
gcloud projects get-iam-policy PROJECT_ID --format=json | \
  python3 -c "
import json, sys
policy = json.load(sys.stdin)
for b in policy['bindings']:
    for m in b['members']:
        if 'gcp-sa-discoveryengine' in m:
            print(m)
"

# Grant Vertex AI roles to it
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com" \
  --role="roles/aiplatform.viewer"
```

### Step 3 — Share the agent with users (required)

Without this step the agent is `ENABLED` in the API but invisible in the Gemini Enterprise UI:

```bash
curl -X PATCH \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  -H "x-goog-user-project: PROJECT_ID" \
  "https://global-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_NUMBER/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents/AGENT_ID?updateMask=sharingConfig" \
  -d '{
    "sharingConfig": {
      "scope": "ALL_USERS"
    }
  }'
```

The agent will now appear in the Gemini Enterprise Agent Gallery.

---

## Developing a New Agent

To build your own agent based on this project:

### 1. Add tools in `demo_agent/agent.py`

A tool is just a plain Python function with a docstring — ADK uses it to generate the tool description for the LLM:

```python
def my_tool(input: str) -> dict:
    """
    Short description of what this tool does.

    Args:
        input: Description of the parameter.

    Returns:
        A dict with the result.
    """
    # your logic here
    return {"result": "..."}
```

### 2. Create a new sub-agent

```python
from google.adk.agents import Agent

my_agent = Agent(
    model="gemini-2.0-flash",
    name="my_agent",
    description="One sentence — used by the orchestrator to decide when to call this agent.",
    instruction="Detailed instructions for what this agent should do and how.",
    tools=[my_tool],
)
```

### 3. Add the sub-agent to the root agent

```python
from google.adk.tools.agent_tool import AgentTool

root_agent = Agent(
    model="gemini-2.0-flash",
    name="demo_agent",
    description="...",
    instruction="...",
    tools=[
        AgentTool(agent=research_agent),
        AgentTool(agent=my_agent),
    ],
)
```

### 4. Test locally, then redeploy

```bash
python main.py run --question "Test my new agent"
python main.py deploy
```

### Key ADK concepts

| Concept | Description |
|---------|-------------|
| `Agent` | Core class for an LLM-backed agent |
| `AgentTool` | Wraps an `Agent` so it can be called as a tool by a parent agent |
| `google_search` | Built-in ADK tool for Google Search grounding (model built-in, not a function call) |
| `AdkApp` | Vertexai wrapper — used for local streaming and deployment |
| `agent_engines.create()` | Deploys the agent to Vertex AI Agent Engine |
| `generate_content_config` | Pass `GenerateContentConfig` to control response modalities, temperature, etc. |

---

## Known Model Limitations

These constraints were discovered during development and are not obvious from the documentation:

### `gemini-2.0-flash-preview-image-generation`

| Constraint | Detail |
|------------|--------|
| **Region** | Only available in `us-central1` — NOT in `europe-west1`, `europe-west4`, etc. |
| **Tools + Images** | Cannot combine `google_search` with `response_modalities=["IMAGE", "TEXT"]` — the API returns 0 generated tokens silently |
| **google_search_retrieval** | Returns `INVALID_ARGUMENT: Factuality is not supported for image or audio response` |
| **AgentTool** | Returns `INVALID_ARGUMENT: Only google search tool is supported for image response` when using sub-agents |
| **Implication** | To generate images, the model must run with **no tools at all** and rely on its built-in knowledge |

### Gemini Enterprise image rendering

Gemini Enterprise will **only display images that arrive as native Gemini API `inline_data`** in the model response. It does **not** render external image URLs embedded in markdown (`![alt](url)`). If you see a broken robot icon instead of an image, the response does not contain `inline_data`.

### `sharingConfig` is required for agent visibility

An agent registered in Gemini Enterprise with state `ENABLED` is **not visible in the Agent Gallery** until you explicitly set a sharing config:

```bash
curl -X PATCH \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  -H "x-goog-user-project: PROJECT_ID" \
  "https://global-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_NUMBER/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents/AGENT_ID?updateMask=sharingConfig" \
  -d '{"sharingConfig": {"scope": "ALL_USERS"}}'
```

---

## Useful Commands

```bash
# List all agents registered in Gemini Enterprise
curl -X GET \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "x-goog-user-project: PROJECT_ID" \
  "https://global-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_ID/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents"

# Delete a registered agent from Gemini Enterprise
curl -X DELETE \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "x-goog-user-project: PROJECT_ID" \
  "https://global-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_NUMBER/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents/AGENT_ID"
```

---

## Further Reading

- [docs/adk-overview.md](docs/adk-overview.md) — ADK concepts and architecture
- [docs/adk-agents.md](docs/adk-agents.md) — Building agents and tools with ADK
- [docs/adk-multi-agent-best-practices.md](docs/adk-multi-agent-best-practices.md) — Multi-agent patterns, best practices, and limitations
- [docs/adk-deployment.md](docs/adk-deployment.md) — Deploying to Vertex AI Agent Engine
- [docs/gemini-enterprise.md](docs/gemini-enterprise.md) — Gemini Enterprise overview
- [docs/adk-gemini-enterprise-integration.md](docs/adk-gemini-enterprise-integration.md) — Full integration reference
