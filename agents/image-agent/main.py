"""
main.py — Local testing and deployment script for the image agent.

Usage:
  # Run locally (default question):
  uv run python main.py run

  # Run locally with a specific question:
  uv run python main.py run --question "What is the Eiffel Tower?"

  # Deploy to Vertex AI Agent Engine:
  uv run python main.py deploy

  # Delete a deployed agent:
  uv run python main.py delete --resource-name projects/.../reasoningEngines/...

  # Register in Gemini Enterprise (after deploy):
  uv run python main.py register --resource-name projects/.../reasoningEngines/...
"""

import asyncio
import argparse
import base64
import datetime as dt
import os

import vertexai
from vertexai import agent_engines

from image_agent.agent import root_agent

_DEFAULT_LOCATION = "us-central1"


def get_client() -> vertexai.Client:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", _DEFAULT_LOCATION)
    if not project:
        raise EnvironmentError("GOOGLE_CLOUD_PROJECT environment variable is not set.")
    return vertexai.Client(project=project, location=location)


# ---------------------------------------------------------------------------
# Local testing
# ---------------------------------------------------------------------------

async def run_local(question: str) -> None:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", _DEFAULT_LOCATION)
    if not project:
        raise EnvironmentError("GOOGLE_CLOUD_PROJECT environment variable is not set.")

    os.environ["GOOGLE_CLOUD_PROJECT"] = project
    os.environ["GOOGLE_CLOUD_LOCATION"] = location
    vertexai.init(project=project, location=location)

    app = agent_engines.AdkApp(agent=root_agent)

    print(f"\n{'='*60}")
    print(f"Question: {question}")
    print(f"{'='*60}\n")

    output_dir = os.environ.get("IMAGE_OUTPUT_DIR", "./output")
    os.makedirs(output_dir, exist_ok=True)

    async for event in app.async_stream_query(user_id="local-test-user", message=question):
        if "content" in event:
            for part in event["content"].get("parts", []):
                if "text" in part:
                    print(part["text"], end="", flush=True)
                elif "inline_data" in part:
                    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
                    ext = part["inline_data"].get("mime_type", "image/png").split("/")[-1]
                    path = os.path.join(output_dir, f"generated_{ts}.{ext}")
                    raw = part["inline_data"]["data"]
                    image_bytes = raw if isinstance(raw, bytes) else base64.b64decode(raw + "==")
                    with open(path, "wb") as f:
                        f.write(image_bytes)
                    print(f"\n[Image saved to: {path}]", flush=True)

    print(f"\n\n{'='*60}\n")


# ---------------------------------------------------------------------------
# Deployment
# ---------------------------------------------------------------------------

def deploy() -> str:
    # Equivalent REST call (SDK handles packaging + upload automatically):
    # curl -X POST \
    #   -H "Authorization: Bearer $(gcloud auth print-access-token)" \
    #   -H "Content-Type: application/json" \
    #   "https://LOCATION-aiplatform.googleapis.com/v1/projects/PROJECT_ID/locations/LOCATION/reasoningEngines" \
    #   -d '{"spec": {"packageSpec": {...}, "agentFramework": "ADK"}}'
    staging_bucket = os.environ.get("STAGING_BUCKET")
    if not staging_bucket:
        raise EnvironmentError("STAGING_BUCKET environment variable is not set (e.g. gs://my-bucket).")

    client = get_client()
    app = agent_engines.AdkApp(agent=root_agent)

    print("Deploying image agent (gemini-2.5-flash-image) to Vertex AI Agent Engine...")
    print("This may take a few minutes.\n")

    remote_agent = client.agent_engines.create(
        agent=app,
        config={
            "requirements": [
                "google-cloud-aiplatform[agent_engines,adk]>=1.112",
                "cloudpickle>=3.0",
                "pydantic>=2.0",
            ],
            "extra_packages": ["./image_agent"],
            "staging_bucket": staging_bucket,
        },
    )

    resource_name = remote_agent.api_resource.name
    location = resource_name.split("/")[3]
    gemini_enterprise_url = f"https://{location}-aiplatform.googleapis.com/v1/{resource_name}"

    print("Agent deployed successfully!")
    print(f"\nResource name : {resource_name}")
    print(f"Gemini Enterprise registration URL:\n  {gemini_enterprise_url}")
    print("\nNext step: Register this agent in Gemini Enterprise.")
    print("See docs/adk-gemini-enterprise-integration.md for instructions.")

    return resource_name


def delete(resource_name: str) -> None:
    # curl -X DELETE \
    #   -H "Authorization: Bearer $(gcloud auth print-access-token)" \
    #   "https://LOCATION-aiplatform.googleapis.com/v1/RESOURCE_NAME"
    client = get_client()
    agent = client.agent_engines.get(name=resource_name)
    agent.delete(force=True)
    print(f"Deleted: {resource_name}")


# ---------------------------------------------------------------------------
# Gemini Enterprise registration
# ---------------------------------------------------------------------------

def register(resource_name: str) -> None:
    """Register the deployed agent in Gemini Enterprise (3 steps).

    Step 1 — POST to Discovery Engine API to create the agent entry.
    Step 2 — Grant the Discovery Engine service account IAM roles on the project.
    Step 3 — PATCH sharingConfig so the agent is visible in the Agent Gallery.

    Required env vars: GOOGLE_CLOUD_PROJECT, GEMINI_ENTERPRISE_APP_ID.
    Optional:         GEMINI_ENTERPRISE_ENDPOINT_LOCATION (default: "global").
    """
    import json
    import subprocess
    import urllib.error
    import urllib.request

    import google.auth
    import google.auth.transport.requests

    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    app_id = os.environ.get("GEMINI_ENTERPRISE_APP_ID")
    endpoint_location = os.environ.get("GEMINI_ENTERPRISE_ENDPOINT_LOCATION", "global")

    if not project:
        raise EnvironmentError("GOOGLE_CLOUD_PROJECT is not set.")
    if not app_id:
        raise EnvironmentError("GEMINI_ENTERPRISE_APP_ID is not set.")

    credentials, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    credentials.refresh(google.auth.transport.requests.Request())

    def _request(method: str, url: str, body: dict | None = None) -> dict:
        data = json.dumps(body).encode() if body else None
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Authorization": f"Bearer {credentials.token}",
                "Content-Type": "application/json",
                "x-goog-user-project": project,
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(req) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            raise RuntimeError(
                f"{method} {url} failed [{exc.code}]: {exc.read().decode()}"
            ) from exc

    # Auto-fetch project number (needed for IAM + sharingConfig URL)
    print("Fetching project number...")
    project_number = _request(
        "GET", f"https://cloudresourcemanager.googleapis.com/v1/projects/{project}"
    )["projectNumber"]
    print(f"Project number: {project_number}")

    # Step 1 — Register the agent
    # curl -X POST \
    #   -H "Authorization: Bearer $(gcloud auth print-access-token)" \
    #   -H "Content-Type: application/json" \
    #   -H "x-goog-user-project: PROJECT_ID" \
    #   "https://global-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_ID/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents" \
    #   -d '{"displayName": "...", "description": "...", "adk_agent_definition": {"provisioned_reasoning_engine": {"reasoning_engine": "RESOURCE_NAME"}}}'
    print("\nStep 1: Registering agent in Gemini Enterprise...")
    base = f"https://{endpoint_location}-discoveryengine.googleapis.com/v1alpha"
    agents_url = (
        f"{base}/projects/{project}/locations/global/collections/"
        f"default_collection/engines/{app_id}/assistants/default_assistant/agents"
    )
    agent_data = _request(
        "POST",
        agents_url,
        {
            "displayName": root_agent.name.replace("_", " ").title(),
            "description": root_agent.description,
            "adk_agent_definition": {
                "provisioned_reasoning_engine": {"reasoning_engine": resource_name}
            },
        },
    )
    agent_id = agent_data["name"].split("/")[-1]
    print(f"Agent registered. Agent ID: {agent_id}")

    # Step 2 — Grant IAM permissions to the Discovery Engine service account
    # gcloud projects add-iam-policy-binding PROJECT_ID \
    #   --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com" \
    #   --role="roles/aiplatform.user"
    # gcloud projects add-iam-policy-binding PROJECT_ID \
    #   --member="serviceAccount:service-PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com" \
    #   --role="roles/aiplatform.viewer"
    print("\nStep 2: Granting IAM permissions to Discovery Engine service account...")
    sa = f"service-{project_number}@gcp-sa-discoveryengine.iam.gserviceaccount.com"
    for role in ("roles/aiplatform.user", "roles/aiplatform.viewer"):
        result = subprocess.run(
            [
                "gcloud", "projects", "add-iam-policy-binding", project,
                f"--member=serviceAccount:{sa}",
                f"--role={role}",
                "--quiet",
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            print(f"  Granted {role}")
        else:
            print(f"  Warning: could not grant {role}: {result.stderr.strip()}")

    # Step 3 — Set sharingConfig so the agent appears in the Agent Gallery
    # curl -X PATCH \
    #   -H "Authorization: Bearer $(gcloud auth print-access-token)" \
    #   -H "Content-Type: application/json" \
    #   -H "x-goog-user-project: PROJECT_ID" \
    #   "https://global-discoveryengine.googleapis.com/v1alpha/projects/PROJECT_NUMBER/locations/global/collections/default_collection/engines/APP_ID/assistants/default_assistant/agents/AGENT_ID?updateMask=sharingConfig" \
    #   -d '{"sharingConfig": {"scope": "ALL_USERS"}}'
    print("\nStep 3: Setting sharingConfig to ALL_USERS...")
    _request(
        "PATCH",
        (
            f"{base}/projects/{project_number}/locations/global/collections/"
            f"default_collection/engines/{app_id}/assistants/default_assistant/"
            f"agents/{agent_id}?updateMask=sharingConfig"
        ),
        {"sharingConfig": {"scope": "ALL_USERS"}},
    )
    print("sharingConfig set to ALL_USERS.")

    print("\nAgent is now registered and visible in the Gemini Enterprise Agent Gallery.")
    print(f"Agent ID: {agent_id}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Image Agent — run or deploy")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run the agent locally")
    run_parser.add_argument(
        "--question",
        default="What is the James Webb Space Telescope and what has it discovered?",
        help="The question to ask the agent",
    )

    subparsers.add_parser("deploy", help="Deploy to Vertex AI Agent Engine")

    delete_parser = subparsers.add_parser("delete", help="Delete a deployed agent")
    delete_parser.add_argument("--resource-name", required=True)

    register_parser = subparsers.add_parser(
        "register", help="Register agent in Gemini Enterprise"
    )
    register_parser.add_argument("--resource-name", required=True)

    args = parser.parse_args()

    if args.command == "run":
        asyncio.run(run_local(args.question))
    elif args.command == "deploy":
        deploy()
    elif args.command == "delete":
        delete(args.resource_name)
    elif args.command == "register":
        register(args.resource_name)


if __name__ == "__main__":
    main()
