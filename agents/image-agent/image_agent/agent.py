"""
Image Agent: Knowledge + Native Image Generation

Architecture:
  root_agent (gemini-2.5-flash-image)
  └── (no tools — image generation models do not support tools alongside images)

The root_agent uses its built-in knowledge to answer questions and generates
an image natively as part of its response (inline_data in the Gemini API
response). Gemini Enterprise renders this inline image directly.

ADK features demonstrated:
  - generate_content_config with response_modalities=["IMAGE", "TEXT"]
  - Single-agent pattern with no tools
  - Native image generation via gemini-2.5-flash-image

Limitation: gemini-2.5-flash-image (and all Gemini image generation models)
cannot use google_search or any other tools when image generation is enabled.
The model's built-in knowledge (training cutoff) is used instead.
"""

from google.adk.agents import Agent
from google.genai import types as genai_types


root_agent = Agent(
    model="gemini-2.5-flash-image",
    name="image_agent",
    description=(
        "An agent that answers questions with a factual explanation and a "
        "generated image. Use it to get enriched, visual answers on any topic."
    ),
    instruction=(
        "You are a helpful multimedia assistant. For every user question or topic:\n\n"
        "Respond with:\n"
        "  - A clear, informative answer based on your knowledge\n"
        "  - The most important facts and context about the topic\n"
        "  - A generated image that visually represents the topic\n\n"
        "Always include both a text explanation and an image in your response."
    ),
    tools=[],
    generate_content_config=genai_types.GenerateContentConfig(
        response_modalities=["IMAGE", "TEXT"],
    ),
)
