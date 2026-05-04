"""Chat agent. Wraps the Nebius (OpenAI-compatible) chat completion API and
handles a tool-call loop with a hard cap on rounds."""

import json
import re
from typing import Any, Dict, List, Optional


_THINK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)


def _strip_thinking(text: str) -> str:
    """Qwen3 emits <think>...</think> reasoning blocks. Hide them from the user."""
    if not text:
        return text
    return _THINK_RE.sub("", text).strip()

from openai import OpenAI

from . import ginger_client
from .config import MAX_TOOL_ROUNDS, NEBIUS_API_KEY, NEBIUS_BASE_URL, NEBIUS_MODEL
from .system_prompt import SYSTEM_PROMPT
from .tools import TOOL_SCHEMAS, build_command


class GingerAgent:
    def __init__(
        self,
        client: Optional[OpenAI] = None,
        model: str = NEBIUS_MODEL,
        send_fn=ginger_client.send,
    ):
        self.client = client or OpenAI(
            api_key=NEBIUS_API_KEY,
            base_url=NEBIUS_BASE_URL,
        )
        self.model = model
        self.send = send_fn
        self.messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        self.last_command: Optional[str] = None

    def reset(self) -> None:
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.last_command = None

    def _completion(self) -> Any:
        return self.client.chat.completions.create(
            model=self.model,
            messages=self.messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=0.2,
        )

    def chat(self, user_input: str) -> str:
        self.last_command = None
        self.messages.append({"role": "user", "content": user_input})

        for _ in range(MAX_TOOL_ROUNDS):
            response = self._completion()
            msg = response.choices[0].message

            assistant_entry: Dict[str, Any] = {
                "role": "assistant",
                "content": msg.content or "",
            }
            if msg.tool_calls:
                assistant_entry["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments or "{}",
                        },
                    }
                    for tc in msg.tool_calls
                ]
            self.messages.append(assistant_entry)

            if not msg.tool_calls:
                return _strip_thinking(msg.content or "")

            for tc in msg.tool_calls:
                tool_name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}

                try:
                    command = build_command(tool_name, args)
                except (KeyError, ValueError) as e:
                    tool_response = f"Error building command: {e}"
                else:
                    self.last_command = command
                    tool_response = self.send(command, tool_name=tool_name)

                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": tool_response,
                    }
                )

        # Fell off the loop guard — ask model for a final non-tool reply.
        self.messages.append(
            {
                "role": "system",
                "content": "Tool-call limit reached. Reply to the user without calling tools.",
            }
        )
        final = self.client.chat.completions.create(
            model=self.model,
            messages=self.messages,
            temperature=0.2,
        )
        final_content = _strip_thinking(final.choices[0].message.content or "")
        self.messages.append({"role": "assistant", "content": final_content})
        return final_content
