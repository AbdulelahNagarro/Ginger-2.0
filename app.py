"""Streamlit chat UI for the Ginger Smart Chat Assistant."""

import streamlit as st

from ginger_assistant.agent import GingerAgent
from ginger_assistant.config import NEBIUS_API_KEY, NEBIUS_MODEL
from ginger_assistant.tools import BUTTON_FLOW_TOOLS  # noqa: F401  (kept for clarity)


st.set_page_config(page_title="Ginger Smart Chat", page_icon="💬", layout="centered")


def _ginger_send(command: str, tool_name: str | None = None) -> str:
    """UI version of ginger_client.send: surfaces the command in the chat
    transcript instead of printing to stdout."""
    st.session_state.pending_commands.append(command)

    if tool_name == "log_attendance":
        return "Ginger has shown the attendance form to the user. They can now pick the time and submit."
    if tool_name == "raise_ticket":
        return (
            "Ginger has shown two buttons to the user: "
            "one to raise a new ticket and one to manage existing tickets."
        )
    return f"Ginger executed `{command}` successfully."


def _init_state() -> None:
    if "agent" not in st.session_state:
        st.session_state.agent = GingerAgent(send_fn=_ginger_send)
    if "history" not in st.session_state:
        st.session_state.history = []  # list of {"role", "content", "command"?}
    if "pending_commands" not in st.session_state:
        st.session_state.pending_commands = []


def _render_history() -> None:
    for entry in st.session_state.history:
        with st.chat_message(entry["role"]):
            if entry.get("command"):
                st.code(f">>> SENDING TO GINGER: {entry['command']}", language="text")
            if entry.get("content"):
                st.markdown(entry["content"])


def main() -> None:
    _init_state()

    st.title("💬 Ginger Smart Chat Assistant")
    st.caption(f"Model: `{NEBIUS_MODEL}`  •  Speak English or Arabic")

    with st.sidebar:
        st.subheader("Session")
        if not NEBIUS_API_KEY:
            st.error("NEBIUS_API_KEY is not set. Add it to `.env` and restart.")
        else:
            st.success("Nebius API key loaded.")
        st.write(f"**Model:** `{NEBIUS_MODEL}`")
        if st.button("Reset conversation"):
            st.session_state.agent.reset()
            st.session_state.history = []
            st.session_state.pending_commands = []
            st.rerun()

        with st.expander("What can I ask?", expanded=False):
            st.markdown(
                "- *show me my timesheet*\n"
                "- *log my hours for today*  \/  *أريد تسجيل دوامي*\n"
                "- *apply for leave next week*\n"
                "- *update my emergency contacts*\n"
                "- *who is someone@nagarro.com?*\n"
                "- *follow someone@nagarro.com*\n"
                "- *I need to raise a ticket*\n"
                "- *I will be in office tomorrow*\n"
            )

    _render_history()

    user_input = st.chat_input("Type a message…")
    if not user_input:
        return

    st.session_state.history.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    if not NEBIUS_API_KEY:
        with st.chat_message("assistant"):
            st.error("Cannot reply: NEBIUS_API_KEY is not set.")
        return

    st.session_state.pending_commands = []
    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            try:
                reply = st.session_state.agent.chat(user_input)
            except Exception as e:
                st.error(f"Error: {e}")
                return

        command = st.session_state.pending_commands[0] if st.session_state.pending_commands else None
        if command:
            st.code(f">>> SENDING TO GINGER: {command}", language="text")
        if reply:
            st.markdown(reply)

    st.session_state.history.append(
        {"role": "assistant", "content": reply, "command": command}
    )


if __name__ == "__main__":
    main()
