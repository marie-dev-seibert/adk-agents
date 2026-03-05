# Deploying ADK Agents to Vertex AI Agent Engine

> Source: https://docs.cloud.google.com/agent-builder/agent-engine/quickstart-adk
> Source: https://google.github.io/adk-docs/deploy/agent-engine/
> Source: https://docs.cloud.google.com/agent-builder/agent-engine/use/adk

## What Is Vertex AI Agent Engine?

Vertex AI Agent Engine is a **fully managed Google Cloud service** for deploying, managing, and scaling AI agents. When you deploy an ADK agent there, it becomes a **Reasoning Engine** resource with a stable resource path — which is required for registering the agent in Gemini Enterprise.

## Prerequisites

- Google Cloud project with billing enabled
- IAM roles: **Vertex AI User** + **Storage Admin**
- APIs enabled: **Vertex AI API**, **Cloud Storage API**
- A Cloud Storage bucket for staging (`gs://your-bucket`)

## Step 1 — Install Dependencies

```bash
pip install --upgrade --quiet "google-cloud-aiplatform[agent_engines,adk]>=1.112"
```

## Step 2 — Authenticate

```bash
gcloud auth application-default login
```

## Step 3 — Initialize the SDK

```python
import vertexai

client = vertexai.Client(
    project="YOUR_PROJECT_ID",
    location="us-central1",  # or your preferred region
)
```

Supported locations include `us-central1`, `us-east1`, `europe-west1`, etc.

> **Model availability varies by region.** `gemini-2.0-flash` is broadly available, but `gemini-2.0-flash-preview-image-generation` (required for native image output) is **only available in `us-central1`**. Always deploy to a region that supports your specific model.

## Step 4 — Define Your Agent

```python
from google.adk.agents import Agent
from vertexai import agent_engines

# Define a tool
def get_exchange_rate(
    currency_from: str = "USD",
    currency_to: str = "EUR",
    currency_date: str = "latest"
) -> dict:
    """Retrieves the exchange rate between two currencies on a given date."""
    import requests
    response = requests.get(
        f"https://api.frankfurter.app/{currency_date}",
        params={"from": currency_from, "to": currency_to},
    )
    return response.json()

# Create the agent
agent = Agent(
    model="gemini-2.0-flash",
    name="currency_exchange_agent",
    description="Helps users look up currency exchange rates.",
    tools=[get_exchange_rate],
)

# Wrap in AdkApp for local testing and deployment
app = agent_engines.AdkApp(agent=agent)
```

## Step 5 — Test Locally

```python
import asyncio

async def test():
    async for event in app.async_stream_query(
        user_id="test-user",
        message="What is the exchange rate from USD to SEK today?",
    ):
        print(event)

asyncio.run(test())
```

## Step 6 — Deploy to Vertex AI Agent Engine

```python
remote_agent = client.agent_engines.create(
    agent=app,
    config={
        "requirements": ["google-cloud-aiplatform[agent_engines,adk]"],
        "staging_bucket": "gs://YOUR_STAGING_BUCKET",
    }
)

print(remote_agent.resource_name)
# → projects/PROJECT_ID/locations/LOCATION/reasoningEngines/RESOURCE_ID
```

> Save the `resource_name` — you need it to register the agent in Gemini Enterprise.

What gets uploaded:
- Your ADK agent code
- Declared dependencies

What Agent Engine provides:
- The ADK API server and web UI
- Managed sessions and memory
- Auto-scaling infrastructure

## Step 7 — Test the Deployed Agent

```python
async for event in remote_agent.async_stream_query(
    user_id="test-user",
    message="What is the exchange rate from USD to SEK today?",
):
    print(event)
```

## Step 8 — Retrieve a Deployed Agent Later

```python
adk_app = client.agent_engines.get(
    name="projects/PROJECT_ID/locations/LOCATION/reasoningEngines/RESOURCE_ID"
)
```

## Cleanup

To delete the deployed agent and avoid ongoing charges:

```python
remote_agent.delete(force=True)
```

---

## Deployment Notes

| Topic | Detail |
|-------|--------|
| **Supported language** | Python only (for Agent Engine deployment) |
| **Cost** | Paid service with a no-cost tier |
| **Sessions** | Cloud-managed after deployment (not in-memory) |
| **Memory** | Uses Memory Bank after deployment |
| **Resource path format** | `projects/PROJECT_ID/locations/LOCATION/reasoningEngines/ID` |
| **Region matters** | Deploy to the same region your model is available in |
| **`gemini-2.0-flash-preview-image-generation`** | Only available in `us-central1` |
| **Location compatibility** | Gemini Enterprise app location must be compatible with Agent Engine region (see integration docs) |

---

## Agent Engine URL for Gemini Enterprise

When registering in Gemini Enterprise, the reasoning engine resource path is formatted as:

```
https://LOCATION-aiplatform.googleapis.com/v1/projects/PROJECT_ID/locations/LOCATION/reasoningEngines/ADK_RESOURCE_ID
```

Or in resource name format (used in REST API calls):

```
projects/PROJECT_ID/locations/LOCATION/reasoningEngines/ADK_RESOURCE_ID
```
