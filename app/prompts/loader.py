"""
Prompt loading utilities for the financial analysis agent.
"""

import os
from pathlib import Path


def load_prompt(prompt_name: str) -> str:
    """
    Load a prompt from the prompts directory.

    Args:
        prompt_name: Name of the prompt file (e.g., "system.txt", "supervisor.txt")

    Returns:
        The prompt content as a string

    Raises:
        FileNotFoundError: If the prompt file doesn't exist
    """
    prompts_dir = Path(__file__).parent
    prompt_file = prompts_dir / prompt_name

    if not prompt_file.exists():
        raise FileNotFoundError(f"Prompt file not found: {prompt_file}")

    with open(prompt_file, 'r', encoding='utf-8') as f:
        return f.read().strip()