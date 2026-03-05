# ADK Agent Types and Structure

> Source: https://google.github.io/adk-docs/agents/
> Source: https://docs.cloud.google.com/agent-builder/agent-engine/develop/adk

## Agent Types

### 1. LLM Agents
Use a Large Language Model as their core reasoning engine.

- Understand natural language
- Reason, plan, and generate responses
- Dynamically decide which tools to use
- Best for: language tasks, dynamic decision-making, adaptive behavior

```python
from google.adk.agents import Agent

agent = Agent(
    model="gemini-2.0-flash",
    name="my_agent",
    description="An agent that helps with currency exchange rates.",
    tools=[get_exchange_rate],
)
```

### 2. Workflow Agents
Deterministic orchestrators that control execution flow without relying on an LLM for routing decisions.

| Type | Description |
|------|-------------|
| `SequentialAgent` | Runs sub-agents one after another in a fixed order |
| `ParallelAgent` | Runs sub-agents concurrently |
| `LoopAgent` | Repeats a sub-agent until a condition is met |

Best for: structured pipelines, predictable workflows, ETL-like patterns.

### 3. Custom Agents
Extend `BaseAgent` directly to implement fully custom logic.

Best for: specialized integrations, unique operational requirements.

---

## Comparison

| Aspect | LLM Agent | Workflow Agent | Custom Agent |
|--------|-----------|----------------|--------------|
| **Engine** | Large Language Model | Predefined logic | Custom Python code |
| **Nature** | Non-deterministic | Deterministic | Variable |
| **Routing** | LLM decides | Code decides | Custom decides |
| **Best For** | Language tasks, dynamic decisions | Structured orchestration | Tailored requirements |

---

## Defining Tools

Tools are plain Python functions with type annotations and docstrings. ADK uses the docstring to tell the LLM what the tool does.

```python
def get_exchange_rate(
    currency_from: str = "USD",
    currency_to: str = "EUR",
    currency_date: str = "latest"
) -> dict:
    """
    Retrieves the exchange rate between two currencies on a given date.

    Args:
        currency_from: The source currency (ISO code, e.g. "USD").
        currency_to: The target currency (ISO code, e.g. "EUR").
        currency_date: Date in YYYY-MM-DD format, or "latest".

    Returns:
        A dict with the exchange rate data.
    """
    import requests
    response = requests.get(
        f"https://api.frankfurter.app/{currency_date}",
        params={"from": currency_from, "to": currency_to},
    )
    return response.json()
```

Tools are passed to the agent at construction time:

```python
agent = Agent(
    model="gemini-2.0-flash",
    name="currency_agent",
    tools=[get_exchange_rate],
)
```

---

## Session Management

Sessions maintain conversation context for a user interaction.

```python
# Create a session
session = await app.async_create_session(user_id="user-123")

# List sessions
sessions = await app.async_list_sessions(user_id="user-123")

# Query with a session
async for event in app.async_stream_query(
    user_id="user-123",
    session_id=session.id,
    message="What is the exchange rate from USD to EUR?",
):
    print(event)
```

> Locally: sessions are in-memory.
> After deployment: sessions are cloud-managed (Memory Bank).

---

## Memory Management

Memory lets agents retain information across multiple sessions.

```python
from google.adk.tools.memory import PreloadMemoryTool

agent = Agent(
    model="gemini-2.0-flash",
    name="memory_agent",
    tools=[PreloadMemoryTool()],  # enables cross-session memory retrieval
)

# Add a session to memory
await app.async_add_session_to_memory(session_id=session.id, user_id="user-123")

# Search memory
results = await app.async_search_memory(user_id="user-123", query="exchange rate")
```

---

## Multi-Agent Systems

Complex applications combine multiple agent types:

- **LLM agents** handle intelligent execution
- **Workflow agents** manage process flow
- **Custom agents** provide specialized capabilities

Agents can delegate to sub-agents (hierarchical coordination), enabling sophisticated collaborative problem-solving.

Sub-agents are wrapped with `AgentTool` so the parent agent can call them as tools:

```python
from google.adk.tools.agent_tool import AgentTool

root_agent = Agent(
    model="gemini-2.0-flash",
    name="root",
    tools=[AgentTool(agent=sub_agent)],
)
```

---

## `generate_content_config` — Controlling Model Output

The `generate_content_config` parameter passes a `GenerateContentConfig` directly to the model. Use it to control response modalities, temperature, safety settings, etc.

```python
from google.genai import types as genai_types

agent = Agent(
    model="gemini-2.0-flash-preview-image-generation",
    name="image_agent",
    generate_content_config=genai_types.GenerateContentConfig(
        response_modalities=["IMAGE", "TEXT"],
    ),
)
```

**Important restrictions:**

- Do NOT set `tools`, `system_instruction`, or `response_schema` inside `generate_content_config` — ADK manages these separately and will raise a `ValueError`.
- `response_modalities` controls whether the model outputs text, images, or audio in its response.

---

## `google_search` — Built-in Search Tool

`google_search` from `google.adk.tools` is a **model built-in tool**, not a regular function-call tool. When added to an agent, it registers `types.Tool(google_search=types.GoogleSearch())` in the model config, enabling the model to use Google Search internally.

```python
from google.adk.tools import google_search

agent = Agent(
    model="gemini-2.0-flash",
    tools=[google_search],
)
```

**Known limitations:**

| Model | Compatibility |
|-------|--------------|
| `gemini-2.0-flash` | ✅ Works |
| `gemini-2.0-flash-preview-image-generation` + `response_modalities=["IMAGE","TEXT"]` | ❌ Silently returns 0 tokens — mutually exclusive |
| Any model + `google_search_retrieval` + image response | ❌ `INVALID_ARGUMENT: Factuality is not supported for image or audio response` |

The underlying reason is that Google Search grounding ("factuality") and image/audio generation are mutually exclusive capabilities in the Gemini API.

---

## Callbacks

Callbacks run at specific points in agent execution:

```python
def my_callback(callback_context):
    # runs before/after tool calls, model calls, etc.
    print(f"Agent step: {callback_context}")
```

Useful for: logging, input/output validation, modifying behavior, auditing.
