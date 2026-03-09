# Image Agent

Answers any question with both a **text explanation** and a **natively generated image** in the same response. The image is rendered inline by Gemini Enterprise — no external URLs or storage needed.

## ADK Features Demonstrated

| Feature | Where |
|---|---|
| `generate_content_config` | Passes `GenerateContentConfig` to control response modalities |
| `response_modalities=["IMAGE","TEXT"]` | Tells the model to return both a text part and an `inline_data` image |
| No-tool agent | Image generation is incompatible with tools in this model — shows a valid single-capability agent |

## Architecture

```
root_agent  (gemini-2.5-flash-image)
└── no tools
```

A single agent with no tools. The model uses its built-in knowledge to answer the question and generates the image in one response.

> **Model constraint:** All Gemini image generation models (`gemini-2.5-flash-image`, etc.) do not support function calling or tools. Adding any tools causes an `INVALID_ARGUMENT` error. This is a deliberate architectural split in the Gemini API — there is no single model that generates images and calls tools simultaneously.

---

## Setup

### 1. Install dependencies

```bash
cd agents/image-agent
uv sync
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env`:

```env
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1         # gemini-2.5-flash-image: us-central1, europe-west1, and others
STAGING_BUCKET=gs://your-staging-bucket
IMAGE_OUTPUT_DIR=./output                 # where generated images are saved locally
GEMINI_ENTERPRISE_APP_ID=your-app-id      # only needed for register
GEMINI_ENTERPRISE_ENDPOINT_LOCATION=global
```

---

## Running Locally

```bash
# Default question
uv run python main.py run

# Custom question
uv run python main.py run --question "What is the Aurora Borealis?"

# From the repo root
make image-agent-run
make image-agent-run Q="What is the Aurora Borealis?"
```

The agent prints the text response and saves the generated image to `./output/generated_<timestamp>.png`.

---

## Deploying to Vertex AI Agent Engine

```bash
uv run python main.py deploy
# or
make image-agent-deploy
```

This packages `image_agent/`, uploads it to `STAGING_BUCKET`, and creates a Reasoning Engine on Vertex AI. Takes a few minutes. When done it prints:

```
Resource name : projects/PROJECT_NUMBER/locations/us-central1/reasoningEngines/RESOURCE_ID
Gemini Enterprise registration URL: https://...
```

**Save the resource name** — you need it for the next step.

---

## Registering in Gemini Enterprise

After deploying, register the agent so it appears in the Gemini Enterprise Agent Gallery:

```bash
uv run python main.py register --resource-name projects/.../reasoningEngines/RESOURCE_ID
# or
make image-agent-register RESOURCE_NAME=projects/.../reasoningEngines/RESOURCE_ID
```

This runs three steps automatically:

1. **Registers** the agent via the Discovery Engine API
2. **Grants IAM** — gives the Discovery Engine service account `roles/aiplatform.user` and `roles/aiplatform.viewer`
3. **Sets sharing** — patches `sharingConfig: ALL_USERS` so the agent is visible in the Agent Gallery

Requires `GEMINI_ENTERPRISE_APP_ID` in your `.env`.

---

## Deleting a Deployment

```bash
uv run python main.py delete --resource-name projects/.../reasoningEngines/RESOURCE_ID
# or
make image-agent-delete RESOURCE_NAME=projects/.../reasoningEngines/RESOURCE_ID
```

---

## Code Walkthrough

### `image_agent/agent.py`

The entire agent is a single `Agent` instance:

```python
from google.adk.agents import Agent
from google.genai import types as genai_types

root_agent = Agent(
    model="gemini-2.5-flash-image",
    name="image_agent",
    description="...",   # used by Gemini Enterprise to route queries
    instruction="...",   # system prompt for the model
    tools=[],            # no tools — required for image generation
    generate_content_config=genai_types.GenerateContentConfig(
        response_modalities=["IMAGE", "TEXT"],
    ),
)
```

The `generate_content_config` is the key: `response_modalities=["IMAGE", "TEXT"]` tells the Gemini API to include an `inline_data` image part alongside the text part in every response.

### How Gemini Enterprise renders the image

Gemini Enterprise natively renders `inline_data` image parts. The agent does not need to upload images to Cloud Storage or return URLs — the base64-encoded image bytes in the response are rendered directly in the UI.

### Handling `inline_data` in local testing

When running locally, the agent saves generated images to disk:

```python
raw = part["inline_data"]["data"]   # base64 string from ADK serialization
image_bytes = base64.b64decode(raw + "==")   # add padding before decoding
```

The `+ "=="` padding is necessary because ADK may strip base64 padding when serializing events to dict.
