"""Helpers for the reasoning (thinking) text of a model response.

Standard library only, so the tests can load this file directly.

The gateway sends the reasoning of a response in a separate `reasoning_content`
field (some backends use `reasoning`). Rocket Web shows it in a collapsible block
above the answer and never mixes it into the answer text. A response without
reasoning produces no block at all.
"""


def extract_reasoning(part) -> str:
    """Return the reasoning text of a message or a stream delta, or an empty string."""
    if not isinstance(part, dict):
        return ""
    for key in ("reasoning_content", "reasoning"):
        value = part.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def quote_lines(text: str) -> str:
    return "\n".join(
        (f"> {line}" if not line.startswith(">") else line)
        for line in text.splitlines()
    )


def reasoning_details(text, duration=None) -> str:
    """Return the collapsible block for `text`, or an empty string when it is blank.

    `duration` is the thinking time in seconds. `None` means still thinking.
    """
    if not isinstance(text, str) or not text.strip():
        return ""
    body = quote_lines(text)
    if duration is None:
        return (
            '<details type="reasoning" done="false">\n'
            f"<summary>Thinking…</summary>\n{body}\n</details>\n"
        )
    return (
        f'<details type="reasoning" done="true" duration="{int(duration)}">\n'
        f"<summary>Thought for {int(duration)} seconds</summary>\n{body}\n</details>\n"
    )


def compose_message_content(message) -> str:
    """Return the displayed content of a non-streaming message.

    The reasoning block comes first, then the answer. The answer is returned
    unchanged when there is no reasoning.
    """
    answer = ""
    if isinstance(message, dict) and isinstance(message.get("content"), str):
        answer = message["content"]
    block = reasoning_details(extract_reasoning(message), 0)
    if not block:
        return answer
    return f"{block}\n{answer}".strip() if answer.strip() else block.strip()


def close_reasoning_block(block, now) -> None:
    """Stamp the end time and duration on a reasoning block that is still open."""
    if block.get("type") == "reasoning" and block.get("duration") is None:
        block["ended_at"] = now
        block["duration"] = int(now - block.get("started_at", now))


__all__ = [
    "close_reasoning_block",
    "compose_message_content",
    "extract_reasoning",
    "reasoning_details",
]
