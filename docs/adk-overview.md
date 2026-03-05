# Agent Development Kit (ADK) — Overview

> Source: https://google.github.io/adk-docs/get-started/about/
> Source: https://docs.cloud.google.com/agent-builder/agent-development-kit/overview
> GitHub: https://github.com/google/adk-python

## What Is ADK?

The **Agent Development Kit (ADK)** is an open-source, code-first framework for building, evaluating, and deploying AI agents. It is:

- Optimized for **Gemini** and the Google ecosystem
- **Model-agnostic** — supports other LLMs too
- **Deployment-agnostic** — runs locally, on Cloud Run, GKE, or Vertex AI Agent Engine
- Designed to make **agent development feel like regular software development**

## Design Philosophy

ADK aims to give developers full control and flexibility while providing the structure needed to build production-ready agents. It supports everything from simple single-step agents to complex multi-agent pipelines.

## Core Components

| Component | Purpose |
|-----------|---------|
| **Agent** | The central reasoning/execution unit |
| **Tools** | Functions that let agents interact with external APIs, databases, and services |
| **Callbacks** | Custom code that runs at specific points in agent execution (for validation, logging, etc.) |
| **Session** | Maintains conversation context and history for a user interaction |
| **State** | Working memory within a session |
| **Memory** | Cross-session retention of user information |
| **Artifacts** | Saved files and binary data associated with a session |
| **Events** | Basic units of communication — messages, replies, tool calls |
| **Runner** | Orchestrates execution flow and coordinates agent interactions |

## Supported Languages

| Language | Status |
|----------|--------|
| Python | Supported (primary, most documented) |
| TypeScript | Supported |
| Java | Supported |
| Go | Supported |

## Deployment Options

| Target | Description |
|--------|-------------|
| **Vertex AI Agent Engine** | Fully managed Google Cloud service — recommended for production |
| **Cloud Run** | Serverless container deployment |
| **Google Kubernetes Engine (GKE)** | Container orchestration for complex setups |
| **Local / Dev UI** | For development and testing via CLI or browser-based UI |

## Key Capabilities

- **Multi-agent systems** with hierarchical agent coordination
- **Rich tool integration** — custom functions, built-in tools, external APIs
- **Flexible orchestration** — deterministic workflows and LLM-driven dynamic routing
- **Native streaming** — real-time bidirectional interactions
- **Built-in evaluation** — systematic performance assessment
- **Session & memory management** — persistent context across conversations

## Installation

```bash
pip install --upgrade google-cloud-aiplatform[agent_engines,adk]>=1.112
```

## Documentation Resources

- Open-source docs: https://google.github.io/adk-docs/
- Google Cloud docs: https://docs.cloud.google.com/agent-builder/agent-development-kit/overview
- GitHub (Python): https://github.com/google/adk-python
- `llms.txt` (AI editor index): https://google.github.io/adk-docs/llms.txt
