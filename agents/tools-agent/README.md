# Tools Agent

A utility agent with three custom tools: date/time lookup, math expression evaluation, and unit conversion. Demonstrates how plain Python functions become LLM-callable tools in ADK.

## ADK Features Demonstrated

| Feature | Where |
|---|---|
| Custom Python function tools | Any function with a docstring becomes a tool |
| Docstring-driven schema | ADK auto-generates the tool name, description, and parameter schema from the function signature and docstring |
| Multiple tools on one agent | Agent picks the right tool based on context |
| Structured tool return values | Tools return dicts; the LLM receives them as structured data |

## Architecture

```
root_agent  (gemini-2.5-flash)
├── tool: get_current_datetime()
├── tool: calculate(expression)
└── tool: convert_units(value, from_unit, to_unit)
```

A single agent with three custom tools. No sub-agents needed — all logic lives in plain Python functions. `gemini-2.5-flash` is the best GA model for function calling: fast, cost-efficient, with strong tool-use capability and thinking mode for complex multi-step tool chains.

---

## Setup

### 1. Install dependencies

```bash
cd agents/tools-agent
uv sync
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env`:

```env
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
STAGING_BUCKET=gs://your-staging-bucket
GEMINI_ENTERPRISE_APP_ID=your-app-id      # only needed for register
GEMINI_ENTERPRISE_ENDPOINT_LOCATION=global
```

---

## Running Locally

```bash
# Default question (tests all three tools)
uv run python main.py run

# Custom question
uv run python main.py run --question "What is 15% of 847, and how many kilograms is 180 pounds?"

# From the repo root
make tools-agent-run
make tools-agent-run Q="Convert 37 celsius to fahrenheit and what day of the week is today?"
```

---

## Deploying to Vertex AI Agent Engine

```bash
uv run python main.py deploy
# or
make tools-agent-deploy
```

Save the **resource name** from the output — you need it for registration.

---

## Registering in Gemini Enterprise

```bash
uv run python main.py register --resource-name projects/.../reasoningEngines/RESOURCE_ID
# or
make tools-agent-register RESOURCE_NAME=projects/.../reasoningEngines/RESOURCE_ID
```

Three steps run automatically: register agent → grant IAM → set sharing to ALL_USERS.

Requires `GEMINI_ENTERPRISE_APP_ID` in your `.env`.

---

## Deleting a Deployment

```bash
uv run python main.py delete --resource-name projects/.../reasoningEngines/RESOURCE_ID
# or
make tools-agent-delete RESOURCE_NAME=projects/.../reasoningEngines/RESOURCE_ID
```

---

## Code Walkthrough

### How custom tools work in ADK

A tool is just a Python function. ADK reads the **function name**, **docstring**, and **type-annotated signature** to build the tool schema that the LLM sees. No manual schema definition is needed.

```python
def calculate(expression: str) -> dict:
    """
    Evaluates a mathematical expression and returns the result.

    Supports standard arithmetic (+, -, *, /), exponentiation (**),
    modulo (%), and common math functions: sqrt, sin, cos, tan, log, pi, e.

    Args:
        expression: The mathematical expression to evaluate, e.g. "sqrt(144) + 2**8".

    Returns:
        A dict with keys: expression (the input), result (the numeric result),
        or error (if the expression is invalid).
    """
    ...
```

From this function, ADK generates:
- **Tool name:** `calculate`
- **Description:** the first paragraph of the docstring
- **Parameter schema:** `expression: string` with the `Args:` description
- **Return description:** from the `Returns:` section

### `tools_agent/tools.py`

Contains all three tool functions. The tools use only Python stdlib (`datetime`, `math`) — no external dependencies needed.

### `tools_agent/agent.py`

Passes the tool functions directly to the `tools` list:

```python
from tools_agent.tools import get_current_datetime, calculate, convert_units

root_agent = Agent(
    model="gemini-2.5-flash",
    name="tools_agent",
    instruction="Always use the appropriate tool. Do not calculate or estimate on your own.",
    tools=[get_current_datetime, calculate, convert_units],
)
```

The agent's instruction explicitly tells it to use tools rather than relying on its own knowledge. This is important for tools that return real-time or computed data.

### Adding your own tool

1. Write a Python function in `tools_agent/tools.py` with a clear docstring and type annotations:

```python
def my_tool(input: str) -> dict:
    """
    Short description of what this tool does and when to use it.

    Args:
        input: Description of the parameter.

    Returns:
        A dict with the result.
    """
    return {"result": "..."}
```

2. Import and add it to the agent's `tools` list in `agent.py`:

```python
from tools_agent.tools import get_current_datetime, calculate, convert_units, my_tool

root_agent = Agent(
    ...
    tools=[get_current_datetime, calculate, convert_units, my_tool],
)
```
