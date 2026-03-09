# ADK Agent Monorepo — Makefile
#
# Prerequisites: uv (https://docs.astral.sh/uv/getting-started/installation/)
#
# Each agent is self-contained under agents/<name>/.
# Copy agents/<name>/.env.example to agents/<name>/.env and fill in your values
# before running any command.
#
# Usage:
#   make install              Install dependencies for all agents
#   make <agent>-run          Run an agent locally
#   make <agent>-deploy       Deploy an agent to Vertex AI Agent Engine
#   make <agent>-delete       Delete a deployed agent (requires RESOURCE_NAME=...)
#   make help                 Show this help

.PHONY: help install \
	image-agent-run image-agent-deploy image-agent-delete image-agent-register \
	research-agent-run research-agent-deploy research-agent-delete research-agent-register \
	tools-agent-run tools-agent-deploy tools-agent-delete tools-agent-register \
	workflow-agent-run workflow-agent-deploy workflow-agent-delete workflow-agent-register

# ---------------------------------------------------------------------------
# Help
# ---------------------------------------------------------------------------

help:
	@echo ""
	@echo "ADK Agent Monorepo"
	@echo "=================="
	@echo ""
	@echo "Setup:"
	@echo "  make install                  Install dependencies for all agents"
	@echo ""
	@echo "image-agent (native image generation):"
	@echo "  make image-agent-run              Run locally (default question)"
	@echo "  make image-agent-run Q='...'      Run locally with a custom question"
	@echo "  make image-agent-deploy           Deploy to Vertex AI Agent Engine"
	@echo "  make image-agent-register         Register in Gemini Enterprise (requires RESOURCE_NAME=...)"
	@echo "  make image-agent-delete           Delete deployment (requires RESOURCE_NAME=...)"
	@echo ""
	@echo "research-agent (multi-agent with google_search subagents):"
	@echo "  make research-agent-run           Run locally"
	@echo "  make research-agent-run Q='...'   Run with a custom question"
	@echo "  make research-agent-deploy        Deploy to Vertex AI Agent Engine"
	@echo "  make research-agent-register      Register in Gemini Enterprise (requires RESOURCE_NAME=...)"
	@echo "  make research-agent-delete        Delete deployment (requires RESOURCE_NAME=...)"
	@echo ""
	@echo "tools-agent (custom Python function tools):"
	@echo "  make tools-agent-run              Run locally"
	@echo "  make tools-agent-run Q='...'      Run with a custom question"
	@echo "  make tools-agent-deploy           Deploy to Vertex AI Agent Engine"
	@echo "  make tools-agent-register         Register in Gemini Enterprise (requires RESOURCE_NAME=...)"
	@echo "  make tools-agent-delete           Delete deployment (requires RESOURCE_NAME=...)"
	@echo ""
	@echo "workflow-agent (SequentialAgent pipeline):"
	@echo "  make workflow-agent-run           Run locally"
	@echo "  make workflow-agent-run T='...'   Run with a custom topic"
	@echo "  make workflow-agent-deploy        Deploy to Vertex AI Agent Engine"
	@echo "  make workflow-agent-register      Register in Gemini Enterprise (requires RESOURCE_NAME=...)"
	@echo "  make workflow-agent-delete        Delete deployment (requires RESOURCE_NAME=...)"
	@echo ""

# ---------------------------------------------------------------------------
# Install all agents
# ---------------------------------------------------------------------------

install:
	@echo "Installing dependencies for all agents..."
	cd agents/image-agent && uv sync
	cd agents/research-agent && uv sync
	cd agents/tools-agent && uv sync
	cd agents/workflow-agent && uv sync
	@echo "Done."

# ---------------------------------------------------------------------------
# image-agent
# ---------------------------------------------------------------------------

image-agent-run:
	cd agents/image-agent && uv run python main.py run $(if $(Q),--question "$(Q)",)

image-agent-deploy:
	cd agents/image-agent && uv run python main.py deploy

image-agent-delete:
	@test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required. Usage: make image-agent-delete RESOURCE_NAME=projects/.../reasoningEngines/..." && exit 1)
	cd agents/image-agent && uv run python main.py delete --resource-name "$(RESOURCE_NAME)"

image-agent-register:
	@test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required. Usage: make image-agent-register RESOURCE_NAME=projects/.../reasoningEngines/..." && exit 1)
	cd agents/image-agent && uv run python main.py register --resource-name "$(RESOURCE_NAME)"

# ---------------------------------------------------------------------------
# research-agent
# ---------------------------------------------------------------------------

research-agent-run:
	cd agents/research-agent && uv run python main.py run $(if $(Q),--question "$(Q)",)

research-agent-deploy:
	cd agents/research-agent && uv run python main.py deploy

research-agent-delete:
	@test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required. Usage: make research-agent-delete RESOURCE_NAME=projects/.../reasoningEngines/..." && exit 1)
	cd agents/research-agent && uv run python main.py delete --resource-name "$(RESOURCE_NAME)"

research-agent-register:
	@test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required. Usage: make research-agent-register RESOURCE_NAME=projects/.../reasoningEngines/..." && exit 1)
	cd agents/research-agent && uv run python main.py register --resource-name "$(RESOURCE_NAME)"

# ---------------------------------------------------------------------------
# tools-agent
# ---------------------------------------------------------------------------

tools-agent-run:
	cd agents/tools-agent && uv run python main.py run $(if $(Q),--question "$(Q)",)

tools-agent-deploy:
	cd agents/tools-agent && uv run python main.py deploy

tools-agent-delete:
	@test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required. Usage: make tools-agent-delete RESOURCE_NAME=projects/.../reasoningEngines/..." && exit 1)
	cd agents/tools-agent && uv run python main.py delete --resource-name "$(RESOURCE_NAME)"

tools-agent-register:
	@test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required. Usage: make tools-agent-register RESOURCE_NAME=projects/.../reasoningEngines/..." && exit 1)
	cd agents/tools-agent && uv run python main.py register --resource-name "$(RESOURCE_NAME)"

# ---------------------------------------------------------------------------
# workflow-agent
# ---------------------------------------------------------------------------

workflow-agent-run:
	cd agents/workflow-agent && uv run python main.py run $(if $(T),--topic "$(T)",)

workflow-agent-deploy:
	cd agents/workflow-agent && uv run python main.py deploy

workflow-agent-delete:
	@test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required. Usage: make workflow-agent-delete RESOURCE_NAME=projects/.../reasoningEngines/..." && exit 1)
	cd agents/workflow-agent && uv run python main.py delete --resource-name "$(RESOURCE_NAME)"

workflow-agent-register:
	@test -n "$(RESOURCE_NAME)" || (echo "Error: RESOURCE_NAME is required. Usage: make workflow-agent-register RESOURCE_NAME=projects/.../reasoningEngines/..." && exit 1)
	cd agents/workflow-agent && uv run python main.py register --resource-name "$(RESOURCE_NAME)"
