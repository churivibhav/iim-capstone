"""Prompts for the banking agent, kept as Markdown files next to this module.

Placeholders such as {bank_name} are filled in with str.format when a prompt is loaded.
"""

from pathlib import Path

PROMPTS_DIR = Path(__file__).parent

# Sections of the system prompt, in the order the LLM sees them
INSTRUCTION_SECTIONS = [
    "persona",
    "language",
    "output_rules",
    "call_flow",
    "guardrails",
]


def load(name: str, **values: str) -> str:
    """Read prompts/<name>.md and fill in its placeholders."""
    return (
        (PROMPTS_DIR / f"{name}.md")
        .read_text(encoding="utf-8")
        .strip()
        .format(**values)
    )


def instructions(persona: str = "persona", **values: str) -> str:
    """The agent's full system prompt, assembled from its sections.

    `persona` swaps the first section, e.g. "human_persona" for the colleague a call
    is transferred to.
    """
    sections = [persona, *INSTRUCTION_SECTIONS[1:]]
    return "\n\n".join(load(name, **values) for name in sections)
