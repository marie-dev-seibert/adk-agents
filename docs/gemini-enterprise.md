# Gemini Enterprise

> Source: https://docs.cloud.google.com/gemini/enterprise/docs
> Source: https://cloud.google.com/gemini-enterprise

## What Is Gemini Enterprise?

Gemini Enterprise is Google Cloud's enterprise AI assistant and agentic platform. It acts as an intranet search engine, AI assistant, and agent host in one product — giving organizations a single interface to search enterprise data, ask complex questions, and run AI agents.

It combines:
- Google's most advanced **Gemini models**
- **Pre-built connectors** to enterprise tools
- **Custom AI agent** hosting (via ADK, Dialogflow, A2A, etc.)
- **Permissions-aware** access to internal data

## Core Features

### Unified Search
- Single multimodal search interface over enterprise information
- Pre-built connectors: Confluence, Jira, Microsoft SharePoint, ServiceNow, and more
- Cross-platform connectivity: cloud platforms, CRMs, productivity tools, legacy systems
- SSO and user-level access controls built in

### Conversational AI Assistant
- Answer complex questions using enterprise data
- Contextual assistance tailored to the organization's knowledge base
- Supports large data volumes across multiple formats

### Agent Platform
- Host and manage AI agents (Google-made, third-party, or custom-built)
- Centralized agent gallery and admin controls
- Support for ADK agents, Dialogflow agents, and Agent-to-Agent (A2A) protocol

## Relationship to Other Products

| Product | Purpose |
|---------|---------|
| **Gemini Enterprise** | Organizational search, task execution, agent hosting |
| **NotebookLM Enterprise** | Personal research and knowledge organization |
| **Vertex AI Agent Engine** | Managed runtime where ADK agents are deployed |
| **Discovery Engine API** | Underlying API powering Gemini Enterprise's agent registration |

## Architecture Overview

```
┌─────────────────────────────────────┐
│          Gemini Enterprise          │
│                                     │
│  ┌──────────┐  ┌─────────────────┐  │
│  │  Search  │  │  AI Assistant   │  │
│  └──────────┘  └─────────────────┘  │
│                                     │
│  ┌──────────────────────────────┐   │
│  │       Agent Gallery          │   │
│  │  - Google Agents             │   │
│  │  - Employee-Created Agents   │   │
│  │  - Custom Org Agents (ADK)   │   │
│  └──────────────────────────────┘   │
└─────────────────────────────────────┘
          │
          ▼ (calls via Discovery Engine API)
┌─────────────────────────────────────┐
│      Vertex AI Agent Engine         │
│  (ADK agents deployed here)         │
└─────────────────────────────────────┘
```

## Key Concepts

- **App** — A Gemini Enterprise application linked to a project and data stores
- **Assistant** — The default assistant within an app that routes queries to agents
- **Agent Gallery** — Where users discover and invoke agents
- **Authorization** — OAuth 2.0 credentials configured so agents can access Google Cloud resources on behalf of users
