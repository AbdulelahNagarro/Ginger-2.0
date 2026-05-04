"""Stub Ginger client. In production this would post the command to the real
Ginger bot. For now we just print the outgoing command and return a fake
response string suitable for the LLM to summarize."""

from .tools import BUTTON_FLOW_TOOLS


_BUTTON_FLOW_RESPONSES = {
    "log_attendance": "Ginger has shown the attendance form to the user. They can now pick the time and submit.",
    "raise_ticket": "Ginger has shown two buttons to the user: one to raise a new ticket and one to manage existing tickets.",
}


def send(command: str, tool_name: str | None = None) -> str:
    """'Send' a command to Ginger. Prints it for visibility, returns a fake response."""
    print(f">>> SENDING TO GINGER: {command}")
    if tool_name in BUTTON_FLOW_TOOLS:
        return _BUTTON_FLOW_RESPONSES[tool_name]
    return f"Ginger executed `{command}` successfully."
