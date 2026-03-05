# ADK Agent + Gemini Enterprise — Documentation

This folder contains research and reference documentation for building Google Cloud ADK Agents and integrating them with Gemini Enterprise.

## Documents

| File | Description |
|------|-------------|
| [gemini-enterprise.md](./gemini-enterprise.md) | What Gemini Enterprise is, core features, and architecture |
| [gemini-enterprise-agents.md](./gemini-enterprise-agents.md) | Agent types in Gemini Enterprise and how they are managed |
| [adk-overview.md](./adk-overview.md) | ADK overview, concepts, components, and supported languages |
| [adk-agents.md](./adk-agents.md) | Agent types, tools, multi-agent systems, and session management |
| [adk-deployment.md](./adk-deployment.md) | Deploying ADK agents to Vertex AI Agent Engine |
| [adk-multi-agent-best-practices.md](./adk-multi-agent-best-practices.md) | Multi-agent systems: patterns, best practices, limitations |
| [adk-gemini-enterprise-integration.md](./adk-gemini-enterprise-integration.md) | Registering and managing ADK agents in Gemini Enterprise |

## High-Level Flow

```
Build ADK Agent (Python)
        │
        ▼
Deploy to Vertex AI Agent Engine
(creates a "Reasoning Engine" resource)
        │
        ▼
Register in Gemini Enterprise
(via Console or REST API, using the Reasoning Engine resource path)
        │
        ▼
Agent appears in Gemini Enterprise Agent Gallery
and can be invoked by users/admins
```

## Key Services Involved

- **Google ADK** (`google-adk`) — open-source agent framework
- **Vertex AI Agent Engine** — managed runtime for deploying ADK agents
- **Gemini Enterprise** — enterprise AI assistant and agent platform (uses Discovery Engine API internally)
- **Discovery Engine API** — the underlying API for registering agents in Gemini Enterprise

---

## Key Gotchas (Lessons Learned)

These are non-obvious issues discovered during development that are not clearly documented elsewhere:

### 1. `sharingConfig` is required for agent visibility
An agent registered in Gemini Enterprise starts as `ENABLED` but is **invisible** in the Agent Gallery until you set `sharingConfig`. See [adk-gemini-enterprise-integration.md](./adk-gemini-enterprise-integration.md) Part 4.

### 2. Gemini Enterprise does NOT render external image URLs
Gemini Enterprise only displays images returned as **`inline_data`** in the Gemini API response. Markdown image URLs (`![](https://...)`) are never fetched. The broken robot icon means no `inline_data` was found in the response.

### 3. `google_search` + image generation are mutually exclusive
`gemini-2.0-flash-preview-image-generation` cannot use `google_search` (or any tool) when `response_modalities=["IMAGE","TEXT"]` is set:
- `google_search=GoogleSearch()` → silent 0-token response
- `google_search_retrieval` → `INVALID_ARGUMENT: Factuality is not supported for image or audio response`
- `AgentTool` sub-agents → `INVALID_ARGUMENT: Only google search tool is supported for image response`

### 4. `gemini-2.0-flash-preview-image-generation` is only in `us-central1`
This model is not available in `europe-west1`, `europe-west4`, or other regions. The agent must be deployed to `us-central1`.

### 5. IAM permissions for Discovery Engine → Agent Engine
The Discovery Engine service account needs `roles/aiplatform.user` and `roles/aiplatform.viewer` to invoke the Reasoning Engine. Without this, Gemini Enterprise cannot call the agent.

Service account format: `service-PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com`

### 6. `inline_data.data` base64 padding
When `async_stream_query` returns events, `inline_data.data` is a Pydantic-serialized base64 string that may lack `=` padding. Use `base64.b64decode(raw + "==")` instead of `base64.b64decode(raw)` to avoid `binascii.Error: Incorrect padding`.
