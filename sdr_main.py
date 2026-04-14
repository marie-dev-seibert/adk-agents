"""
sdr_main.py — Local testing and deployment for the SDR Dispatching Agent.

Usage:
  # Run locally (interactive):
  GOOGLE_CLOUD_LOCATION=europe-west1 .venv/bin/python sdr_main.py run

  # Run with a sample SDR input:
  .venv/bin/python sdr_main.py run --question "#GeminiEnterprise #45Seats #MQL Pergolux (pergolux.de) — 80 Vertriebler entlasten, Wunschtermin morgen 10:00"

  # Deploy to Vertex AI Agent Engine:
  .venv/bin/python sdr_main.py deploy

  # Delete a deployed agent:
  .venv/bin/python sdr_main.py delete --resource-name projects/.../reasoningEngines/...
"""

import asyncio
import argparse
import os

import vertexai
from vertexai import agent_engines

from sdr_agent.agent import root_agent

_DEFAULT_LOCATION = "europe-west1"


def get_client() -> vertexai.Client:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", _DEFAULT_LOCATION)
    if not project:
        raise EnvironmentError("GOOGLE_CLOUD_PROJECT environment variable is not set.")
    return vertexai.Client(project=project, location=location)


async def run_local(question: str) -> None:
    """Run the agent locally and stream the response."""
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", _DEFAULT_LOCATION)
    if not project:
        raise EnvironmentError("GOOGLE_CLOUD_PROJECT environment variable is not set.")
    os.environ["GOOGLE_CLOUD_PROJECT"] = project
    os.environ["GOOGLE_CLOUD_LOCATION"] = location
    vertexai.init(project=project, location=location)

    app = agent_engines.AdkApp(agent=root_agent)

    print(f"\n{'='*60}")
    print(f"SDR Input: {question}")
    print(f"{'='*60}\n")

    async for event in app.async_stream_query(
        user_id="sdr-test-user",
        message=question,
    ):
        if "content" in event:
            for part in event["content"].get("parts", []):
                if "text" in part:
                    print(part["text"], end="", flush=True)

    print(f"\n\n{'='*60}\n")


def deploy() -> str:
    """Deploy the agent to Vertex AI Agent Engine."""
    staging_bucket = os.environ.get("STAGING_BUCKET")
    if not staging_bucket:
        raise EnvironmentError(
            "STAGING_BUCKET environment variable is not set (e.g. gs://my-bucket)."
        )
    client = get_client()
    app = agent_engines.AdkApp(agent=root_agent)

    print("Deploying SDR Dispatching Agent to Vertex AI Agent Engine...")
    print("This may take a few minutes.\n")

    remote_agent = client.agent_engines.create(
        agent=app,
        config={
            "requirements": [
                "google-cloud-aiplatform[agent_engines,adk]>=1.112",
                "cloudpickle>=3.0",
                "pydantic>=2.0",
                "dnspython>=2.4",
            ],
            "extra_packages": ["./sdr_agent"],
            "staging_bucket": staging_bucket,
        },
    )

    resource_name = remote_agent.api_resource.name
    location = resource_name.split("/")[3]
    url = f"https://{location}-aiplatform.googleapis.com/v1/{resource_name}"

    print("Agent deployed successfully!")
    print(f"\nResource name : {resource_name}")
    print(f"Gemini Enterprise registration URL:\n  {url}")
    print(
        "\nNext step: Register this agent in Gemini Enterprise.\n"
        "See docs/adk-gemini-enterprise-integration.md for instructions."
    )
    return resource_name


def delete(resource_name: str) -> None:
    """Delete a deployed agent from Vertex AI Agent Engine."""
    client = get_client()
    agent = client.agent_engines.get(name=resource_name)
    agent.delete(force=True)
    print(f"Deleted: {resource_name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="SDR Dispatching Agent — run or deploy")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run the agent locally")
    run_parser.add_argument(
        "--question",
        default=(
            "#GeminiEnterprise #45Seats #MQL Pergolux (pergolux.de) — "
            "80 Vertriebler entlasten, Wunschtermin morgen 10:00"
        ),
        help="The SDR's meeting notes or inquiry",
    )

    subparsers.add_parser("deploy", help="Deploy to Vertex AI Agent Engine")

    delete_parser = subparsers.add_parser("delete", help="Delete a deployed agent")
    delete_parser.add_argument(
        "--resource-name", required=True,
        help="Full resource name of the reasoning engine to delete",
    )

    args = parser.parse_args()
    if args.command == "run":
        asyncio.run(run_local(args.question))
    elif args.command == "deploy":
        deploy()
    elif args.command == "delete":
        delete(args.resource_name)


if __name__ == "__main__":
    main()
