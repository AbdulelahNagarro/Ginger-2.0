# Ginger Smart Chat Assistant

A Streamlit chat UI that puts an LLM layer on top of Nagarro's internal **Ginger** bot. The user chats naturally (English or Arabic); the LLM either replies normally or calls a tool that emits the exact Ginger command a human would have typed. Ginger itself is not modified.

- **LLM provider:** Nebius AI Studio (OpenAI-compatible endpoint)
- **Default model:** `Qwen/Qwen3-32B` (override via `NEBIUS_MODEL`)
- **UI:** Streamlit (`app.py`); a CLI variant (`main.py`) is included for headless use

---

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env and set NEBIUS_API_KEY
```

`.env`:

```
NEBIUS_API_KEY=...
NEBIUS_BASE_URL=https://api.studio.nebius.com/v1/
NEBIUS_MODEL=Qwen/Qwen3-32B
```

## Run

Streamlit chat UI:

```bash
streamlit run app.py
```

CLI fallback:

```bash
python main.py
```

When a tool fires, you'll see the outgoing command rendered as:

```
>>> SENDING TO GINGER: #timesheet --show
```

…followed by the assistant's natural-language summary.

## Tests

```bash
pytest                # unit tests, fully offline (mocked Nebius client)
pytest --live -s      # live tests against the real Nebius API
```

The `--live` flag runs all 20 acceptance cases against Nebius and prints a per-case `[OK]` / `[FAIL]` line, plus a final pass rate.

## Behavior highlights

**Bilingual.** English and Arabic in the same conversation. Tool names and Ginger commands stay in English regardless of input language.

**Timesheet tie-breaker.** A bare `timesheet` (or a typo like `timeshet`, or "fill timesheet") goes straight to the `#timesheet` form for today/past days — no clarifying question. The `--show / --showmore / --addtask / --delete` sub-options only fire when the user explicitly asks to view, list older entries, add a task, or delete an entry.

| User typed | → Sent to Ginger |
|---|---|
| `timesheet` | `#timesheet` |
| `timeshet` | `#timesheet` |
| `fill timesheet` | `#timesheet` |
| `show me my timesheet` | `#timesheet --show` |
| `add a task to my timesheet` | `#timesheet --addtask` |

**Typo / mistyped-command tolerance.** When the user tries to type a Ginger command directly but mistypes the name, drops the leading `#`, or omits the `-email` flag, the assistant recognizes the intent and emits the properly-formatted command. It only asks for clarification when intent is genuinely ambiguous, not just because of a typo.

| User typed | → Sent to Ginger |
|---|---|
| `wois H@nagarro.com` | `#whois -email H@nagarro.com` |
| `#whoi H@nagarro.com` | `#whois -email H@nagarro.com` |
| `whois H@nagarro.com` | `#whois -email H@nagarro.com` |
| `aplyleave` | `#applyleave` |
| `folow ghaya@nagarro.com` | `#follow -email ghaya@nagarro.com` |
| `inofice tomorrow` | `#inofficetomorrow` |

**Sensitive actions confirm first.** `submit_resignation` always asks "Are you sure?" in a prior turn before the tool fires.

**Button-flow tools.** `log_attendance` (`#timesheet`) and `raise_ticket` (`raise a ticket`) trigger forms/buttons inside Ginger; the assistant tells the user what to expect rather than trying to choose for them.

**Reasoning hidden.** Qwen3 emits `<think>…</think>` chain-of-thought tokens; those are stripped before the reply is shown to the user.

## How it works

```
User message
    ↓
GingerAgent.chat()  →  Nebius (OpenAI-compatible)  with tools=[…]
    ↓ if tool_calls
build_command(name, args)  →  "#timesheet --show"
    ↓
ginger_client.send(command)  →  fake response
    ↓
Nebius again, model writes a natural-language summary
    ↓
Reply shown to user
```

A tool-call loop guard caps tool rounds per user turn at 3 (`MAX_TOOL_ROUNDS` in [config.py](ginger_assistant/config.py)).

## Adding a new Ginger command

Three steps in [tools.py](ginger_assistant/tools.py):

1. **Add an entry to `TOOL_SCHEMAS`** — OpenAI function-spec format. Be explicit about *when* to use it; that description is what the model reads.
2. **Add a `_cmd_<name>` builder** — receives the parsed args dict, returns the exact Ginger command string.
3. **Wire it into `COMMAND_BUILDERS`** — `"<tool_name>": _cmd_<name>`.

If the new command kicks off a button/form flow inside Ginger (like `log_attendance` or `raise_ticket`), also add the tool name to `BUTTON_FLOW_TOOLS` and a friendly fake response in [ginger_client.py](ginger_assistant/ginger_client.py).

If the new tool is "sensitive" (resignation-class), tighten the system prompt in [system_prompt.py](ginger_assistant/system_prompt.py) so the model confirms before calling it.

## Tools

### Time, attendance, leave

| Tool | Parameters | Ginger command |
|---|---|---|
| `log_attendance` | — | `#timesheet` |
| `manage_timesheet` | `option` ∈ {show, showmore, addtask, delete} | `#timesheet --<option>` |
| `apply_leave` | — | `#applyleave` |
| `inoffice_status` | `option` ∈ {set, more, delete} | `#inoffice` / `#inoffice --more` / `#inoffice --delete` |
| `inoffice_tomorrow` | — | `#inofficetomorrow` |

### Personal info & profile

| Tool | Parameters | Ginger command |
|---|---|---|
| `view_profile` | — | `#profile` |
| `update_my_info` | `section` ∈ {basicdetails, relationshipdeclaration, emergencycontactdetails} | `#updatemyinfo --<section>` |
| `travel_pref` | — | `#travelpref` |
| `submit_resignation` | — | `#submitmyresignation` *(confirmed first)* |

### People & networking

| Tool | Parameters | Ginger command |
|---|---|---|
| `whois` | `email` | `#whois -email <email>` |
| `follow_user` | `email` | `#follow -email <email>` |
| `unfollow_user` | `email` | `#unfollow -email <email>` |
| `list_following` | — | `#follow --list` |
| `connect` | — | `#connect` |

### Skills, ACE, learning, knowledge

| Tool | Parameters | Ginger command |
|---|---|---|
| `skills` | `option` ∈ {projectskills, endorseskills} | `#skills --<option>` |
| `ace` | `option` ∈ {contributor, reviewer} | `#ace --<option>` |
| `enter_kms` | — | `#entermykms` |
| `lsd_subscribe` | — | `#lsd --subscribe` |
| `sap_subscribe` | — | `#sapcommunities --subscribe` |

### Projects

| Tool | Parameters | Ginger command |
|---|---|---|
| `milestone` | — | `#milestone` |
| `project` | `option` ∈ {updateinfo, updatetags} | `#project --<option>` |

### Tickets (button flow)

| Tool | Parameters | Ginger command |
|---|---|---|
| `raise_ticket` | — | `raise a ticket` *(literal phrase, no `#`; Ginger then shows two buttons)* |

## Project layout

```
ginger_assistant/
├── app.py                       # Streamlit chat UI (primary entrypoint)
├── main.py                      # CLI fallback
├── requirements.txt
├── .env.example
├── ginger_assistant/
│   ├── config.py                # env-var loading
│   ├── system_prompt.py         # agent instructions
│   ├── tools.py                 # TOOL_SCHEMAS + COMMAND_BUILDERS (single source of truth)
│   ├── ginger_client.py         # stub — prints the outgoing command
│   └── agent.py                 # chat loop, tool-call handling, loop guard
└── tests/
    ├── conftest.py              # adds --live flag
    └── test_intents.py          # offline unit tests + opt-in live test
```
