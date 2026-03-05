# Agents in Gemini Enterprise

> Source: https://docs.cloud.google.com/gemini/enterprise/docs/agents-overview
> Source: https://cloud.google.com/gemini-enterprise/agents

## Agent Types

Gemini Enterprise supports four categories of agents:

### 1. Google-Made Agents (Built-in)
Pre-built agents provided by Google:

| Agent | Description |
|-------|-------------|
| **Data Insights** | Analyzes data to uncover trends and patterns across sources |
| **Deep Research** | Enables in-depth topic exploration, performs hundreds of searches, generates reports |
| **Idea Generation** | Supports brainstorming and creative development |

### 2. Employee-Created Agents (No-Code)
- Built using **Agent Designer** — a no-code/low-code visual flow builder
- Lets any employee create single or multi-step agents without writing code
- Must be enabled by admins via the web app's end-user controls
- Available for agents created before January 12, 2026 (managed from Agent Designer)

### 3. Custom Organization Agents
Agents built internally by an organization's developers:

- **ADK Agents** — built with Google's Agent Development Kit and deployed on Vertex AI Agent Engine
- **A2A Protocol Agents** — using the Agent-to-Agent (A2A) open protocol
- **Dialogflow Agents** — using Google's Dialogflow platform

All are manageable through the Gemini Enterprise console.

### 4. Third-Party Agents
Agents from external vendors registered by admins.

---

## Agent States

| State | Description |
|-------|-------------|
| **Private** | Only visible and accessible to the creator |
| **Enabled** | Active and available to authorized users |
| **Suspended** | Temporarily deactivated but still visible in the gallery |
| **Disabled** | Inactive and hidden from the agent gallery |

---

## Admin Management Capabilities

From the **Agents** page in the Gemini Enterprise console, admins can:

- View all registered agents
- Update agent details (name, description)
- Share agents across the organization
- Delete agents
- Manage user permissions for agent access

> Note: Model Armor, when enabled, **does not protect** conversations with ADK agents.

---

## How Agents Are Invoked

When a user sends a query in Gemini Enterprise:
1. The assistant evaluates the query
2. Based on agent **descriptions** (used by the LLM to determine routing), the appropriate agent is selected
3. The agent processes the request and returns a response

This means the **description** you set when registering an agent directly influences when and how the LLM routes queries to it.

---

## Making an Agent Visible (sharingConfig)

An agent registered via the API or Console starts with state `ENABLED` but is **not visible in the Agent Gallery** until sharing is explicitly configured. This is a common gotcha.

**Via REST API (recommended):**

```bash
curl -X PATCH \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  -H "x-goog-user-project: PROJECT_ID" \
  "https://global-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_NUMBER/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents/AGENT_ID?updateMask=sharingConfig" \
  -d '{"sharingConfig": {"scope": "ALL_USERS"}}'
```

**Via Console:**
Agents tab → click agent display name → **User permissions** tab → **Add user**

Until one of these steps is done, the agent is `ENABLED` in the API but **invisible to all users** in the Agent Gallery.

---

## Image Rendering

Gemini Enterprise only renders images that arrive as **native Gemini API `inline_data`** (binary image data embedded in the model response). External image URLs in markdown are **not fetched or displayed** — a broken robot icon is shown instead.

To produce displayable images, the agent must use a model with native image generation:
- Model: `gemini-2.0-flash-preview-image-generation`
- Config: `response_modalities=["IMAGE", "TEXT"]`
- No tools (tools and image generation are mutually exclusive in this model)
