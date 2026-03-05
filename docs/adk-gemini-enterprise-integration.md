# Registering and Managing ADK Agents in Gemini Enterprise

> Source: https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent

## Prerequisites

Before registering an ADK agent in Gemini Enterprise, you need:

- [ ] IAM role: **Discovery Engine Admin**
- [ ] **Discovery Engine API** enabled in your Google Cloud project
- [ ] An existing **Gemini Enterprise app**
- [ ] An ADK agent **deployed on Vertex AI Agent Engine** (see [adk-deployment.md](./adk-deployment.md))

---

## Part 1 — Configure OAuth Authorization (Optional)

If your agent needs to access Google Cloud resources on behalf of users, you must configure OAuth 2.0 credentials first.

### 1a. Create OAuth 2.0 Credentials

1. Go to **APIs & Services > Credentials** in Google Cloud Console
2. Click **Create credentials > OAuth 2.0 client ID**
3. Select **Web application** as the type
4. Add these authorized redirect URIs:
   ```
   https://vertexaisearch.cloud.google.com/oauth-redirect
   https://vertexaisearch.cloud.google.com/static/oauth/oauth.html
   ```
5. Download the JSON file — it contains:
   - `client_id`
   - `client_secret`
   - `authorization_uri`
   - `token_uri`

### 1b. Register the Authorization Resource via REST

```bash
curl -X POST \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  "https://ENDPOINT_LOCATION-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_ID/locations/LOCATION/authorizations?authorizationId=AUTH_ID" \
  -d '{
    "name": "projects/PROJECT_ID/locations/LOCATION/authorizations/AUTH_ID",
    "serverSideOauth2": {
      "clientId": "OAUTH_CLIENT_ID",
      "clientSecret": "OAUTH_CLIENT_SECRET",
      "authorizationUri": "OAUTH_AUTH_URI",
      "tokenUri": "OAUTH_TOKEN_URI"
    }
  }'
```

| Placeholder | Description |
|-------------|-------------|
| `ENDPOINT_LOCATION` | Region for Discovery Engine (e.g., `global`, `us`, `eu`) |
| `PROJECT_ID` | Your Google Cloud project ID |
| `LOCATION` | Location of the authorization resource |
| `AUTH_ID` | A unique ID you choose for this authorization |

---

## Part 2 — Register the ADK Agent

### Option A: Via Google Cloud Console

1. Open **Gemini Enterprise** in Google Cloud Console
2. Select your app → **Agents** tab
3. Click **Add agent > Custom agent via Agent Engine**
4. Configure authorization if needed (from Part 1)
5. Fill in the agent details:
   - **Agent name** — display name shown in the web app
   - **Description** — used by the LLM to decide when to invoke this agent (important!)
   - **Agent Engine reasoning engine resource path** — format:
     ```
     https://LOCATION-aiplatform.googleapis.com/v1/projects/PROJECT_ID/locations/LOCATION/reasoningEngines/ADK_RESOURCE_ID
     ```

### Option B: Via REST API

```bash
curl -X POST \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  "https://ENDPOINT_LOCATION-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_ID/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents" \
  -d '{
    "displayName": "DISPLAY_NAME",
    "description": "DESCRIPTION",
    "adk_agent_definition": {
      "provisioned_reasoning_engine": {
        "reasoning_engine": "projects/PROJECT_ID/locations/REASONING_ENGINE_LOCATION/reasoningEngines/ADK_RESOURCE_ID"
      }
    },
    "authorization_config": {
      "tool_authorizations": ["projects/PROJECT_NUMBER/locations/global/authorizations/AUTH_ID"]
    }
  }'
```

> `authorization_config` is optional — only needed if you configured OAuth in Part 1.

---

## Part 3 — Managing Registered Agents

### List All Agents

```bash
curl -X GET \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://ENDPOINT_LOCATION-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_ID/locations/LOCATION/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents"
```

### Get Agent Details

```bash
curl -X GET \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://ENDPOINT_LOCATION-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_ID/locations/LOCATION/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents/AGENT_ID"
```

### Update an Agent

```bash
curl -X PATCH \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  "https://ENDPOINT_LOCATION-discoveryengine.googleapis.com/v1alpha/AGENT_RESOURCE_NAME" \
  -d '{
    "displayName": "NEW_NAME",
    "description": "NEW_DESCRIPTION",
    "adkAgentDefinition": {
      "provisionedReasoningEngine": {
        "reasoning_engine": "projects/PROJECT_ID/locations/REASONING_ENGINE_LOCATION/reasoningEngines/ADK_RESOURCE_ID"
      }
    }
  }'
```

### Delete an Agent

```bash
curl -X DELETE \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://ENDPOINT_LOCATION-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_ID/locations/LOCATION/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents/AGENT_ID"
```

---

## Location Compatibility

The Gemini Enterprise app location determines which Agent Engine regions are allowed for the Reasoning Engine:

| Gemini Enterprise App Location | Allowed Reasoning Engine Locations |
|--------------------------------|-----------------------------------|
| `global` | Any supported Google Cloud region |
| `us` | `us-central1`, `us-east1`, `us-west1` |
| `eu` | `europe-west1`, `europe-west2`, `europe-central2` |

> Mismatched locations will cause registration errors.

---

## Part 4 — Share the Agent with Users (Required)

This step is **mandatory** for the agent to appear in the Gemini Enterprise Agent Gallery. An `ENABLED` agent without a `sharingConfig` is not visible to any user.

### Option A: Via REST API (Recommended)

```bash
curl -X PATCH \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  -H "x-goog-user-project: PROJECT_ID" \
  "https://ENDPOINT_LOCATION-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_NUMBER/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents/AGENT_ID?updateMask=sharingConfig" \
  -d '{
    "sharingConfig": {
      "scope": "ALL_USERS"
    }
  }'
```

After this call the response will include `"sharingConfig": {"scope": "ALL_USERS"}` and the agent will appear in the Agent Gallery.

### Option B: Via Gemini Enterprise UI

1. Open **Gemini Enterprise** → navigate to your app
2. Click **Agents** in the left navigation
3. Click the **display name** of your registered agent
4. Click the **"User permissions"** tab
5. Click **"Add user"**
6. Choose a member type:
   - **User** — individual email address
   - **Group** — Google Group email
   - **All users** — everyone in the organization (most common for demos)
7. Assign a role and click **Save**

Until this step is completed, the agent will show as `ENABLED` in the API but will **not appear** in the Agent Gallery for any user.

---

## Part 5 — Image Rendering in Gemini Enterprise

Gemini Enterprise **only renders images that are returned as native Gemini API `inline_data`** (base64-encoded bytes embedded in the response). It does **not** fetch or display external image URLs embedded in markdown.

### What works ✅

Use a model that supports native image generation with `response_modalities`:

```python
from google.adk.agents import Agent
from google.genai import types as genai_types

root_agent = Agent(
    model="gemini-2.0-flash-preview-image-generation",
    name="image_agent",
    tools=[],  # NO tools — image gen is incompatible with google_search
    generate_content_config=genai_types.GenerateContentConfig(
        response_modalities=["IMAGE", "TEXT"],
    ),
)
```

The model returns an `inline_data` part in the response that Gemini Enterprise renders natively.

> **Region:** `gemini-2.0-flash-preview-image-generation` is only available in `us-central1`.

### What does NOT work ❌

| Approach | Why it fails |
|----------|-------------|
| Markdown image URL `![](https://storage.googleapis.com/...)` | GE never fetches external URLs — broken robot icon shown |
| `google_search` + `response_modalities=["IMAGE","TEXT"]` | API silently returns 0 generated tokens |
| `google_search_retrieval` + image response | `INVALID_ARGUMENT: Factuality is not supported for image or audio response` |
| `AgentTool` sub-agent in image gen model | `INVALID_ARGUMENT: Only google search tool is supported for image response` |

### Diagnosing the broken robot icon

The broken robot icon in Gemini Enterprise means the agent's response did not contain an `inline_data` image part. Check:

1. Is `response_modalities=["IMAGE", "TEXT"]` set in `generate_content_config`?
2. Are any tools registered? (remove them — they conflict with image generation)
3. Is the model deployed in `us-central1`?
4. Test locally: does `async_stream_query` return an event with `"inline_data"` in its `content.parts`?

### Handling `inline_data` in local testing

When `async_stream_query` returns events, `inline_data.data` is a base64-encoded string (serialized by Pydantic). Add `== ` padding before decoding:

```python
import base64

raw = part["inline_data"]["data"]
if isinstance(raw, bytes):
    image_bytes = raw
else:
    image_bytes = base64.b64decode(raw + "==")
```

---

## Important Limitations

- **Feature status**: ADK agent registration in Gemini Enterprise is currently in **preview**
- **Model Armor**: When enabled, does NOT protect conversations with ADK agents
- **User permissions**: Must be managed separately by admins through the console
- **Image rendering**: Only `inline_data` is rendered — external URLs are not fetched
- **`sharingConfig` required**: An `ENABLED` agent is not visible until sharing is configured (see Part 4)

---

## End-to-End Summary

```
1. Build ADK agent locally (Python + google-adk)
   → If agent needs to produce images: use gemini-2.0-flash-preview-image-generation
     with response_modalities=["IMAGE","TEXT"] and NO tools
   → Deploy to us-central1 (required for image generation model)
        │
2. Deploy to Vertex AI Agent Engine
   → python main.py deploy
   → Save the Reasoning Engine resource path
        │
3. Grant IAM permissions to Discovery Engine service account
   → roles/aiplatform.user + roles/aiplatform.viewer on your project
   → Service account: service-PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com
        │
4. (Optional) Create OAuth 2.0 credentials
   → Register Authorization resource via Discovery Engine API
        │
5. Register ADK agent in Gemini Enterprise
   → Via Console or Discovery Engine API
   → Provide: display name, description, reasoning engine path
   → Agent is created with state ENABLED but NOT YET VISIBLE to users
        │
6. ⚠️  Set sharingConfig (easy to miss — REST API or Console)
   → Without this, the agent is ENABLED but invisible in the Agent Gallery
   → REST: PATCH with updateMask=sharingConfig and {"scope": "ALL_USERS"}
   → Console: Agents tab → click agent → User permissions tab → Add user
        │
7. Agent appears in Gemini Enterprise Agent Gallery
   → Accessible to authorized users
        │
8. Users interact with agent through Gemini Enterprise UI
   → LLM routes queries based on agent description
   → Images in the response must be inline_data (not external URLs)
```
