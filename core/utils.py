import json
import re
import logging

logger = logging.getLogger(__name__)


def extract_json(text: str) -> dict:
    """
    Robustly extract a JSON object from an LLM response string.
    Handles markdown code fences, leading/trailing prose, and stray whitespace.
    Raises ValueError if no valid JSON object is found.
    """
    # Strip markdown fences (```json ... ``` or ``` ... ```)
    text = re.sub(r"```(?:json)?\s*", "", text).strip()

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Fall back to extracting the first {...} block in the string
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError as exc:
            logger.error("JSON extraction failed: %s", exc)
            raise ValueError(f"Could not parse JSON from LLM response: {text!r}") from exc

    raise ValueError(f"No JSON object found in LLM response: {text!r}")
