# ADK Multi-Agent Systems — Best Practices

> Sources:
> - https://google.github.io/adk-docs/agents/multi-agents/
> - https://developers.googleblog.com/developers-guide-to-multi-agent-patterns-in-adk/ (Feb 2026)
> - https://cloud.google.com/blog/topics/developers-practitioners/where-to-use-sub-agents-versus-agents-as-tools
> - https://medium.com/google-cloud/2-minute-adk-sub-agents-vs-agent-tools-fact-sheet-f20bba2c01cd
> - https://github.com/google/adk-python/issues/729

---

## Single Agent vs. Multi-Agent: When to Use Each

### Use a single LlmAgent when

- The task fits in one focused prompt
- The tool set is small (< ~5 tools) and non-overlapping
- No parallel workloads are needed
- Context window is not being strained

### Use multi-agent when

Single agents don't scale. As instructions grow in complexity, the model's adherence to specific rules degrades — the "Jack of all trades, master of none" failure mode. Switch to multi-agent when:

| Signal | Multi-Agent Pattern |
|--------|---------------------|
| Different tasks need different tools or models | Coordinator + specialists |
| Subtasks are independent and can run in parallel | ParallelAgent |
| Output of one step feeds the next | SequentialAgent pipeline |
| Need a generate → validate → refine loop | LoopAgent (generator-critic) |
| Complex workflow with conditional branching | Custom BaseAgent |

---

## The Two Core Mechanisms for Calling Sub-Agents

This is the most important design decision in any multi-agent ADK system.

### Mechanism A: `sub_agents` — Transfer of Control

Pass child agents to a parent via the `sub_agents` parameter. The parent LLM generates a `transfer_to_agent(agent_name='...')` call; ADK intercepts it and hands full control to the named sub-agent.

**Key property: control is transferred — the parent is no longer active.**

```python
from google.adk.agents import LlmAgent

billing_agent = LlmAgent(
    name="BillingSpecialist",
    model="gemini-2.0-flash",
    description="Handles billing inquiries, invoices, charges, refunds, and payment issues.",
    instruction="You are a billing expert. Help users with their billing questions.",
    tools=[billing_db_tool],
)

tech_agent = LlmAgent(
    name="TechSupportSpecialist",
    model="gemini-2.0-flash",
    description="Troubleshoots technical issues, software bugs, API errors, and performance problems.",
    instruction="You are a technical support specialist. Diagnose and resolve technical issues.",
    tools=[diagnostic_tool],
)

coordinator = LlmAgent(
    name="CustomerServiceCoordinator",
    model="gemini-2.0-flash",
    instruction="""You are a customer service coordinator.
    Route requests:
    - Billing, invoices, charges, refunds → BillingSpecialist
    - Technical issues, bugs, errors → TechSupportSpecialist
    Do not answer these yourself — always transfer to the appropriate specialist.""",
    sub_agents=[billing_agent, tech_agent],
)
```

**Additional controls:**

```python
# Prevent sub-agents from bouncing back to the parent or transferring to peers
billing_agent = LlmAgent(
    ...,
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)
```

---

### Mechanism B: `AgentTool` — Sub-Agent as a Tool

Wrap a child agent with `AgentTool` and add it to the parent's `tools` list. The parent LLM calls it like any other tool, gets the response, and continues its own reasoning.

**Key property: the parent retains control and receives the sub-agent's output.**

```python
from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

research_agent = Agent(
    model="gemini-2.0-flash",
    name="ResearchAgent",
    description="Searches the web for accurate, up-to-date information on any topic.",
    tools=[google_search],
)

root_agent = Agent(
    model="gemini-2.0-flash",
    name="root_agent",
    instruction="""Use ResearchAgent to gather information, then synthesize the results
    into a clear, well-structured response.""",
    tools=[AgentTool(agent=research_agent)],
)
```

Use `skip_summarization=True` to bypass LLM-based summarization of the sub-agent's response when it is already well-formatted:

```python
AgentTool(agent=research_agent, skip_summarization=True)
```

---

### Comparison: `sub_agents` vs. `AgentTool`

| Dimension | `sub_agents` | `AgentTool` |
|-----------|--------------|-------------|
| Control after invocation | Transferred to sub-agent | Parent retains control |
| Sub-agent result | Sub-agent handles full turn | Returned as tool output |
| Best use | Routing / full-intent delegation | Sub-task within a larger goal |
| `temp:` state sharing | Shared (same InvocationContext) | **Not shared** (new invocation context) |
| Multimodal output | Works correctly | ⚠️ Known bug — see below |
| Analogy | Handing off a phone call | Asking a colleague a specific question |

> **Multimodal bug (AgentTool):** When a sub-agent invoked via `AgentTool` produces image or binary content, the content is stripped and the tool returns `{'result': ''}`. This is a confirmed ADK bug (GitHub issue [#729](https://github.com/google/adk-python/issues/729)). **Workaround**: use `sub_agents` instead of `AgentTool` for multimodal workflows.

---

## Best Practices for Agent Design

### Instructions

The `instruction` field is the most critical parameter. ADK's own docs say: *"Be clear and specific — avoid ambiguity."*

- **State the role and goal upfront**: "You are a billing expert. Your job is..."
- **Explain when to use each tool**: Don't just list tools — explain *when* and *why* to invoke them
- **Specify output format**: JSON, markdown, plain text, etc.
- **Use Markdown for long instructions**: Headings and bullet points improve model adherence
- **Include few-shot examples** for edge cases
- **Inject session state** with `{key}` syntax; use `{key?}` for optional keys to suppress errors if the key is not yet set

```python
summarizer = LlmAgent(
    name="SummarizerAgent",
    model="gemini-2.0-flash",
    instruction="""You are a technical document summarizer.

Summarize the structured data previously extracted from the document:
{structured_data?}

Steps:
1. Read {structured_data?} carefully
2. Write a 3-paragraph summary covering: key findings, action items, risks
3. Use plain English suitable for a non-technical executive

Output format:
## Key Findings
[bullet points]

## Action Items
[numbered list]

## Risks
[bullet points]""",
    output_key="final_summary",
)
```

### Descriptions

The `description` field is used by the **parent LLM to decide routing**. It is the sub-agent's "API contract."

- **Be specific and distinctive**: the LLM differentiates between agents using descriptions
- **Focus on WHAT the agent handles**, not HOW it works
- **Avoid overlap**: similar descriptions lead to unreliable routing

```python
# Poor — too similar, routing will be unreliable
LlmAgent(name="AgentA", description="Helps with user questions")
LlmAgent(name="AgentB", description="Answers user queries")

# Good — distinctive and action-oriented
LlmAgent(
    name="BillingAgent",
    description="Handles billing inquiries including invoices, charges, refunds, payment methods, and subscription management.",
)
LlmAgent(
    name="TechAgent",
    description="Troubleshoots technical issues including software bugs, API errors, integration failures, and performance problems.",
)
```

### Tool Design

- **Return structured dicts**: always `{"status": "success", "data": ...}` or `{"status": "error", "error_message": "..."}`
- **Write descriptive docstrings**: the LLM reads them to decide when to call a tool
- **Handle errors in the tool**: catch exceptions and return error status instead of letting them crash the agent
- **Never raise exceptions from tools**: return structured error responses instead

```python
def fetch_customer_record(customer_id: str) -> dict:
    """Retrieves full customer record from the CRM.

    Use this when you need customer details such as name, email, subscription
    tier, or billing history. Do not use for order status.

    Args:
        customer_id: Unique customer ID in format CUST-XXXXXX.

    Returns:
        Dict with customer details, or error status.
    """
    try:
        record = crm_client.get_customer(customer_id)
        return {"status": "success", "customer": record}
    except CustomerNotFoundError:
        return {"status": "error", "error_message": f"Customer {customer_id} not found"}
    except Exception as e:
        return {"status": "error", "error_message": str(e)}
```

---

## Orchestration Patterns

### Pattern 1: Sequential Pipeline

Agents run in fixed order. Each agent's `output_key` feeds the next agent via `{key}` state injection.

**Best for:** Document processing, multi-stage data transformation, ETL pipelines.

```python
from google.adk.agents import LlmAgent, SequentialAgent

parser = LlmAgent(
    name="ParserAgent",
    model="gemini-2.0-flash",
    instruction="Parse the raw input and extract all text content.",
    tools=[pdf_parser_tool],
    output_key="raw_text",
)

extractor = LlmAgent(
    name="ExtractorAgent",
    model="gemini-2.0-flash",
    instruction="""Extract structured data from this raw text:

{raw_text}

Return JSON with: entities, dates, monetary_amounts, action_items.""",
    output_key="structured_data",
)

summarizer = LlmAgent(
    name="SummarizerAgent",
    model="gemini-2.0-flash",
    instruction="""Generate an executive summary from this structured data:

{structured_data}

Write 3 paragraphs: key findings, risks, and recommendations.""",
    output_key="final_summary",
)

pipeline = SequentialAgent(
    name="DocumentPipeline",
    sub_agents=[parser, extractor, summarizer],
)
```

**How state flows:** All agents in a SequentialAgent share the same `InvocationContext`. `output_key` writes the agent's final text to `session.state[key]`. The `{key}` placeholder in subsequent instructions is resolved before the LLM call.

---

### Pattern 2: Coordinator / Dispatcher

A central LlmAgent routes requests to specialist sub-agents based on intent.

**Best for:** Customer service routing, intent-based dispatch, mixed-domain chatbots.

```python
coordinator = LlmAgent(
    name="CustomerServiceCoordinator",
    model="gemini-2.0-flash",
    instruction="""You are a customer service coordinator. Route requests only — do not answer yourself.

    - Billing, invoices, charges, refunds, subscriptions → BillingSpecialist
    - Technical issues, bugs, errors, API failures → TechSupportSpecialist
    - Product features, pricing questions → ProductInfoSpecialist

    If the request is unclear, ask ONE clarifying question to determine the category.""",
    sub_agents=[billing_specialist, tech_support, product_info],
)
```

---

### Pattern 3: Parallel Fan-Out / Gather

ParallelAgent runs multiple sub-agents concurrently, then a subsequent agent synthesizes the results.

**Best for:** Multi-source research, multi-dimensional code review, reducing latency on independent tasks.

```python
from google.adk.agents import ParallelAgent, SequentialAgent, LlmAgent

security_scanner = LlmAgent(
    name="SecurityAuditor",
    model="gemini-2.0-flash",
    instruction="Check the provided code for security vulnerabilities: injections, XSS, auth flaws.",
    output_key="security_report",
)

style_checker = LlmAgent(
    name="StyleEnforcer",
    model="gemini-2.0-flash",
    instruction="Check the provided code for style issues: naming conventions, formatting, PEP8.",
    output_key="style_report",
)

performance_analyzer = LlmAgent(
    name="PerformanceAnalyst",
    model="gemini-2.0-flash",
    instruction="Analyze the code's time/space complexity and potential performance bottlenecks.",
    output_key="performance_report",
)

parallel_reviews = ParallelAgent(
    name="CodeReviewSwarm",
    sub_agents=[security_scanner, style_checker, performance_analyzer],
)

synthesizer = LlmAgent(
    name="ReviewSynthesizer",
    model="gemini-2.0-flash",
    instruction="""Produce a consolidated PR review from these specialist reports:

Security: {security_report}
Style: {style_report}
Performance: {performance_report}

Prioritize issues by severity.""",
)

code_review_workflow = SequentialAgent(
    name="CodeReviewPipeline",
    sub_agents=[parallel_reviews, synthesizer],
)
```

> ⚠️ **Race condition warning:** ParallelAgent sub-agents run concurrently and share `session.state`. Each agent **must write to a unique `output_key`**. If two agents write to the same key, the behavior is undefined.

---

### Pattern 4: Generator-Critic Loop (Validation)

A LoopAgent contains a generator and a critic. The loop repeats until the critic signals completion or `max_iterations` is reached.

**Best for:** SQL validation, compliance checking, iterative correctness improvement.

```python
from google.adk.agents import LlmAgent, LoopAgent
from google.adk.tools import ToolContext

def exit_loop(tool_context: ToolContext) -> dict:
    """Call this tool when the generated content passes all validation criteria."""
    tool_context.actions.escalate = True
    return {"status": "loop_complete"}

generator = LlmAgent(
    name="SQLGenerator",
    model="gemini-2.0-flash",
    instruction="""Generate a valid SQL query for the user's request.

Previous feedback (if any): {feedback?}
Apply that feedback to fix any issues from the previous iteration.

Output only the SQL query.""",
    output_key="draft",
)

critic = LlmAgent(
    name="SQLValidator",
    model="gemini-2.0-flash",
    instruction="""Validate this SQL query: {draft}

Check for: syntax errors, missing references, SQL injection risks, performance issues.

If ALL checks pass: call exit_loop.
If issues remain: describe each issue clearly.""",
    output_key="feedback",
    tools=[exit_loop],
)

validation_loop = LoopAgent(
    name="SQLValidationLoop",
    sub_agents=[generator, critic],
    max_iterations=5,  # Always set a hard limit
)
```

> ⚠️ **Always set `max_iterations`:** LoopAgent has no built-in termination logic. Without a hard limit, a loop can run indefinitely if the `escalate` signal is never triggered.

---

### Pattern 5: Iterative Refinement

Similar to generator-critic, but focused on qualitative improvement rather than correctness validation.

```python
writer = LlmAgent(
    name="ContentWriter",
    model="gemini-2.0-flash",
    instruction="""Write a blog post section on the given topic.
Previous editorial feedback (if any): {critique?}
Apply that feedback to improve the writing.""",
    output_key="draft_content",
)

editor = LlmAgent(
    name="ContentEditor",
    model="gemini-2.0-flash",
    instruction="""Review this section: {draft_content}

Evaluate: clarity, engagement, accuracy, and tone.
If quality is excellent (score ≥ 8/10 on all dimensions): call signal_done.
Otherwise: provide specific, actionable feedback.""",
    output_key="critique",
    tools=[signal_done],  # Sets tool_context.actions.escalate = True
)

refinement_loop = LoopAgent(
    name="ContentRefinementLoop",
    sub_agents=[writer, editor],
    max_iterations=4,
)
```

---

### Pattern 6: Hierarchical Decomposition

Multi-level agent trees where high-level agents delegate to mid-level coordinators via `AgentTool`, which in turn use leaf specialists.

**Best for:** Complex research-to-action pipelines, enterprise automation.

```python
# Leaf specialists
web_researcher = LlmAgent(
    name="WebResearcher",
    description="Searches the web and extracts current information on any topic.",
    tools=[google_search, web_scraper],
)

data_analyst = LlmAgent(
    name="DataAnalyst",
    description="Analyzes numerical data and produces statistical summaries.",
    tools=[calculate_stats, generate_chart],
)

# Mid-level: uses specialists as tools
research_coordinator = LlmAgent(
    name="ResearchCoordinator",
    model="gemini-2.0-flash",
    description="Conducts comprehensive research by combining web search and data analysis.",
    instruction="""For any research topic:
    1. Use WebResearcher to gather information from multiple sources
    2. Use DataAnalyst to analyze numerical findings
    3. Synthesize into a comprehensive research brief""",
    tools=[
        AgentTool(agent=web_researcher),
        AgentTool(agent=data_analyst),
    ],
)

# Root orchestrator: uses mid-level agent as sub-agent
root_agent = LlmAgent(
    name="ProjectOrchestrator",
    model="gemini-2.0-flash",
    instruction="Route research requests to ResearchCoordinator and execution tasks to ActionAgent.",
    sub_agents=[research_coordinator, action_agent],
)
```

---

## Session State and Data Flow

### State Prefix Scoping

| Prefix | Scope | Persisted? |
|--------|-------|------------|
| *(none)* | Current session | Yes (with VertexAI/Database SessionService) |
| `temp:` | Current invocation only | Never |
| `user:` | All sessions for this user | Yes (requires persistent SessionService) |
| `app:` | All users, all sessions | Yes (requires persistent SessionService) |

### How State Flows Between Agents

| Context | State sharing |
|---------|---------------|
| SequentialAgent / ParallelAgent | Sub-agents share the same `InvocationContext` — `temp:` state and session state are shared |
| AgentTool | New invocation context — `temp:` state is **not shared** with the parent; session state IS shared |
| `transfer_to_agent` (sub_agents) | Same session, but parent is no longer active after transfer |

### Recommended Patterns

**`output_key` (simplest):** Stores the agent's final text response directly to `session.state[key]`.

```python
LlmAgent(..., output_key="analysis_results")
# Next agent uses: {analysis_results}
```

**Tool-based writes (for structured data):**

```python
def save_findings(findings: str, tool_context: ToolContext) -> dict:
    """Save research findings to session state."""
    tool_context.state["research_findings"] = findings
    return {"status": "saved"}
```

**State injection into instructions:**

```python
LlmAgent(
    instruction="""Synthesize these findings:

Research: {research_findings}
Analysis: {analysis_results?}  # ? = optional, no error if key is missing

Produce a final report."""
)
```

> ⚠️ **Never write to `session.state` directly** on a Session object retrieved from `SessionService`. Always use `callback_context.state` or `tool_context.state`. Direct writes bypass event history, break persistence, and are not thread-safe.

---

## Error Handling

### In Tools

```python
def call_external_api(endpoint: str, payload: dict) -> dict:
    """Calls the external service API."""
    try:
        response = requests.post(endpoint, json=payload, timeout=10)
        response.raise_for_status()
        return {"status": "success", "data": response.json()}
    except requests.Timeout:
        return {"status": "error", "error_type": "timeout",
                "error_message": "API timed out after 10s"}
    except requests.HTTPError as e:
        return {"status": "error", "error_type": "http_error",
                "error_message": f"API returned {e.response.status_code}"}
    except Exception as e:
        return {"status": "error", "error_type": "unexpected",
                "error_message": str(e)}
```

### Callbacks for Safety and Observability

Callbacks run at specific lifecycle points (before/after model calls, before/after tool calls):

```python
from google.adk.agents.callback_context import CallbackContext

def safety_check(callback_context: CallbackContext):
    """Block prohibited content before reaching the model."""
    if contains_prohibited_content(callback_context.user_content):
        return "I cannot assist with that request."
    return None  # None = proceed normally

def audit_log(callback_context: CallbackContext):
    """Log every model response for auditing."""
    log_to_audit_trail(
        agent=callback_context.agent_name,
        session=callback_context.session_id,
        response=callback_context.model_response,
    )

agent = LlmAgent(
    name="SafeAgent",
    model="gemini-2.0-flash",
    instruction="...",
    before_model_callback=safety_check,
    after_model_callback=audit_log,
)
```

### Graceful Fallback in Custom Agents

```python
from google.adk.agents import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event
from typing import AsyncGenerator

class ResilientOrchestrator(BaseAgent):
    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        try:
            async for event in self.primary_agent.run_async(ctx):
                yield event
            if not ctx.session.state.get("primary_result"):
                # Primary succeeded but returned nothing — use fallback
                async for event in self.fallback_agent.run_async(ctx):
                    yield event
        except Exception as e:
            ctx.session.state["error"] = str(e)
            async for event in self.error_handler_agent.run_async(ctx):
                yield event
```

---

## Known Limitations

| Limitation | Detail | Workaround |
|-----------|--------|------------|
| **AgentTool strips multimodal content** | Sub-agents via `AgentTool` that produce image/binary output return `{'result': ''}` (GitHub [#729](https://github.com/google/adk-python/issues/729)) | Use `sub_agents` instead for multimodal workflows |
| **`temp:` state not shared in AgentTool** | AgentTool creates its own invocation context — `temp:` state from the parent is not visible to the sub-agent | Use non-prefixed session state keys or pass data explicitly via the tool call input |
| **One parent per agent instance** | Adding the same agent instance to two different parents raises `ValueError` | Instantiate separate agent objects for each parent |
| **No circular graphs** | Agent graphs must be trees — cyclic references are not supported | Design hierarchical trees; use `disallow_transfer_to_peers` to prevent sibling loops |
| **Built-in tools in sub-agents** | In ADK ≤ v1.15.0, built-in tools (Code Execution, Google Search) cannot be used inside sub-agents | Upgrade to ADK ≥ v1.16.0, or use `bypass_multi_tools_limit=True` for `GoogleSearchTool` |
| **`google_search` + image generation** | `gemini-2.0-flash-preview-image-generation` returns 0 tokens when `google_search` is enabled alongside `response_modalities=["IMAGE","TEXT"]` | Remove tools entirely; the image generation model must run without tools |
| **ParallelAgent race conditions** | Sub-agents share `session.state`; concurrent writes to the same key produce undefined behavior | Use unique `output_key` per sub-agent |
| **LoopAgent no auto-termination** | Loop runs forever without a `max_iterations` limit or `escalate=True` signal | Always set `max_iterations`; provide an `exit_loop` tool in the critic agent |

---

## Quick-Reference Decision Guide

```
Need to produce images in the response?
  → gemini-2.0-flash-preview-image-generation, no tools, us-central1 only

Sub-agent produces images or binary content?
  → Use sub_agents (not AgentTool) — AgentTool strips multimodal output

Need the parent to continue reasoning after the sub-agent responds?
  → AgentTool

Need to hand off the full user intent to a specialist?
  → sub_agents (transfer_to_agent)

Multiple independent subtasks to run at once?
  → ParallelAgent (each agent must have a unique output_key)

Need to validate/refine output iteratively?
  → LoopAgent with max_iterations + exit_loop tool

Processing a document through stages?
  → SequentialAgent with output_key chaining

Complex workflow that none of the above covers?
  → Custom BaseAgent
```

---

## Development Tips

- **Start simple.** Begin with a single agent, then extract sub-agents as complexity grows. The Google Developers Blog (Feb 2026): *"Start with sequential chains, debug thoroughly, then add complexity. Avoid nested loop systems initially."*
- **Use the ADK Dev UI's State tab** to monitor `session.state` in real time and trace data flow across agents.
- **Test agents in isolation** before composing them into a multi-agent system.
- **Write unit tests for tools** before wiring them into agents — tool bugs are far easier to debug outside of an agent loop.
- **Use descriptive agent names and `output_key` values** — they appear in session state and logs, making debugging much easier.
