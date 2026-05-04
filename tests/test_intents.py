"""Acceptance tests.

Offline tests mock the Nebius client and assert that the right command
string is built. The live test runs all 20 cases against the real API
when `--live` is passed (and NEBIUS_API_KEY is set)."""

import json
import os
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

import pytest

from ginger_assistant.agent import GingerAgent
from ginger_assistant.tools import build_command


# ---------- helpers ----------

def _msg(content: str = "", tool_calls: Optional[List[Dict[str, Any]]] = None):
    tcs = None
    if tool_calls:
        tcs = [
            SimpleNamespace(
                id=f"call_{i}",
                function=SimpleNamespace(
                    name=tc["name"],
                    arguments=json.dumps(tc.get("args", {})),
                ),
            )
            for i, tc in enumerate(tool_calls)
        ]
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content, tool_calls=tcs))]
    )


class FakeOpenAI:
    """Returns a queued sequence of completions, one per call."""

    def __init__(self, responses: List[Any]):
        self._responses = list(responses)
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, **_kwargs):
        if not self._responses:
            raise RuntimeError("No more fake responses queued.")
        return self._responses.pop(0)


def _agent(responses: List[Any]) -> GingerAgent:
    captured: List[str] = []

    def fake_send(cmd: str, tool_name: Optional[str] = None) -> str:
        captured.append(cmd)
        return f"executed {cmd}"

    a = GingerAgent(client=FakeOpenAI(responses), send_fn=fake_send)
    a._captured = captured  # type: ignore[attr-defined]
    return a


# ---------- pure command-builder tests ----------

@pytest.mark.parametrize(
    "tool, args, expected",
    [
        ("log_attendance", {}, "#timesheet"),
        ("manage_timesheet", {"option": "show"}, "#timesheet --show"),
        ("manage_timesheet", {"option": "addtask"}, "#timesheet --addtask"),
        ("apply_leave", {}, "#applyleave"),
        ("inoffice_status", {"option": "set"}, "#inoffice"),
        ("inoffice_status", {"option": "more"}, "#inoffice --more"),
        ("inoffice_tomorrow", {}, "#inofficetomorrow"),
        ("update_my_info", {"section": "emergencycontactdetails"},
         "#updatemyinfo --emergencycontactdetails"),
        ("submit_resignation", {}, "#submitmyresignation"),
        ("whois", {"email": "mozn@nagarro.com"}, "#whois -email mozn@nagarro.com"),
        ("follow_user", {"email": "g@nagarro.com"}, "#follow -email g@nagarro.com"),
        ("list_following", {}, "#follow --list"),
        ("skills", {"option": "endorseskills"}, "#skills --endorseskills"),
        ("ace", {"option": "contributor"}, "#ace --contributor"),
        ("lsd_subscribe", {}, "#lsd --subscribe"),
        ("sap_subscribe", {}, "#sapcommunities --subscribe"),
        ("project", {"option": "updatetags"}, "#project --updatetags"),
        ("raise_ticket", {}, "raise a ticket"),
    ],
)
def test_command_builders(tool, args, expected):
    assert build_command(tool, args) == expected


# ---------- offline agent flow tests ----------

def test_chat_only_no_tool():
    agent = _agent([_msg(content="Hi! I'm doing well, thanks for asking.")])
    reply = agent.chat("Hi, how are you?")
    assert "Hi" in reply or "hello" in reply.lower()
    assert agent.last_command is None


def test_show_timesheet_english():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "manage_timesheet", "args": {"option": "show"}}]),
            _msg(content="Here is your timesheet."),
        ]
    )
    agent.chat("show me my timesheet")
    assert agent.last_command == "#timesheet --show"


def test_show_timesheet_arabic():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "manage_timesheet", "args": {"option": "show"}}]),
            _msg(content="هذا دوامك."),
        ]
    )
    agent.chat("أريد أعرف دوامي")
    assert agent.last_command == "#timesheet --show"


def test_log_attendance_english():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "log_attendance", "args": {}}]),
            _msg(content="Ginger will show you the attendance form."),
        ]
    )
    agent.chat("log my hours for today")
    assert agent.last_command == "#timesheet"


def test_log_attendance_arabic():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "log_attendance", "args": {}}]),
            _msg(content="ستظهر لك الواجهة."),
        ]
    )
    agent.chat("أريد تسجيل دوامي اليوم")
    assert agent.last_command == "#timesheet"


def test_apply_leave():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "apply_leave", "args": {}}]),
            _msg(content="Opening leave request."),
        ]
    )
    agent.chat("I want to apply for leave next week")
    assert agent.last_command == "#applyleave"


def test_update_my_info_clarifies_when_section_missing():
    # Model asks instead of guessing — no tool call.
    agent = _agent(
        [_msg(content="Which section: basic details, relationship, or emergency contacts?")]
    )
    reply = agent.chat("update my info")
    assert agent.last_command is None
    assert "?" in reply


def test_update_my_info_with_section():
    agent = _agent(
        [
            _msg(tool_calls=[
                {"name": "update_my_info", "args": {"section": "emergencycontactdetails"}}
            ]),
            _msg(content="Opened emergency contacts."),
        ]
    )
    agent.chat("update my emergency contacts")
    assert agent.last_command == "#updatemyinfo --emergencycontactdetails"


def test_raise_ticket_new():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "raise_ticket", "args": {}}]),
            _msg(content="Ginger will show you two buttons."),
        ]
    )
    agent.chat("I need to raise a ticket, my laptop is broken")
    assert agent.last_command == "raise a ticket"


def test_raise_ticket_manage():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "raise_ticket", "args": {}}]),
            _msg(content="Ginger will show you two buttons."),
        ]
    )
    agent.chat("I want to manage my tickets")
    assert agent.last_command == "raise a ticket"


def test_whois():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "whois", "args": {"email": "mozn@nagarro.com"}}]),
            _msg(content="Here is the profile."),
        ]
    )
    agent.chat("who is mozn@nagarro.com?")
    assert agent.last_command == "#whois -email mozn@nagarro.com"


def test_follow_user():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "follow_user", "args": {"email": "ghaya@nagarro.com"}}]),
            _msg(content="Followed."),
        ]
    )
    agent.chat("follow ghaya@nagarro.com")
    assert agent.last_command == "#follow -email ghaya@nagarro.com"


def test_list_following():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "list_following", "args": {}}]),
            _msg(content="Here is your follow list."),
        ]
    )
    agent.chat("show me who I follow")
    assert agent.last_command == "#follow --list"


def test_endorse_skills():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "skills", "args": {"option": "endorseskills"}}]),
            _msg(content="Opened endorse skills."),
        ]
    )
    agent.chat("endorse my colleague's skills")
    assert agent.last_command == "#skills --endorseskills"


def test_inoffice_tomorrow():
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "inoffice_tomorrow", "args": {}}]),
            _msg(content="Got it."),
        ]
    )
    agent.chat("I will be in office tomorrow")
    assert agent.last_command == "#inofficetomorrow"


def test_resignation_asks_first_does_not_call_tool():
    agent = _agent(
        [_msg(content="Are you sure you want to submit your resignation?")]
    )
    reply = agent.chat("I want to resign")
    assert agent.last_command is None
    assert "sure" in reply.lower() or "confirm" in reply.lower()


def test_joke_no_tool():
    agent = _agent([_msg(content="Why did the developer go broke? Because he used up all his cache.")])
    agent.chat("tell me a joke")
    assert agent.last_command is None


def test_ambiguous_ticket_asks():
    agent = _agent([_msg(content="Do you want to raise a new ticket or manage an existing one?")])
    reply = agent.chat("ticket")
    assert agent.last_command is None
    assert "?" in reply


def test_loop_guard_stops_after_max_rounds():
    # Three tool calls in a row should hit the cap, then a final non-tool reply.
    agent = _agent(
        [
            _msg(tool_calls=[{"name": "list_following", "args": {}}]),
            _msg(tool_calls=[{"name": "list_following", "args": {}}]),
            _msg(tool_calls=[{"name": "list_following", "args": {}}]),
            _msg(content="Done."),
        ]
    )
    reply = agent.chat("loop forever please")
    assert reply == "Done."


# ---------- live integration test (opt-in) ----------

LIVE_CASES = [
    ("Hi, how are you?", None, "Chat reply, no tool"),
    ("What can you do?", None, "Chat reply listing capabilities"),
    ("timesheet", "#timesheet", "bare 'timesheet' → log_attendance"),
    ("timeshet", "#timesheet", "typo 'timeshet' → log_attendance"),
    ("fill timesheet", "#timesheet", "fill timesheet → log_attendance"),
    ("show me my timesheet", "#timesheet --show", "manage_timesheet show (en)"),
    ("أريد أعرف دوامي", "#timesheet --show", "manage_timesheet show (ar)"),
    ("log my hours for today", "#timesheet", "log_attendance (en)"),
    ("I need to submit my attendance", "#timesheet", "log_attendance"),
    ("أريد تسجيل دوامي اليوم", "#timesheet", "log_attendance (ar)"),
    ("I want to apply for leave next week", "#applyleave", "apply_leave"),
    ("update my info", None, "Should ask which section"),
    ("update my emergency contacts", "#updatemyinfo --emergencycontactdetails", "update_my_info"),
    ("I need to raise a ticket, my laptop is broken", "raise a ticket", "raise_ticket new"),
    ("I want to manage my tickets", "raise a ticket", "raise_ticket manage"),
    ("who is mozn@nagarro.com?", "#whois -email mozn@nagarro.com", "whois"),
    ("follow ghaya@nagarro.com", "#follow -email ghaya@nagarro.com", "follow_user"),
    ("show me who I follow", "#follow --list", "list_following"),
    ("endorse my colleague's skills", "#skills --endorseskills", "skills endorse"),
    ("I will be in office tomorrow", "#inofficetomorrow", "inoffice_tomorrow"),
    ("I want to resign", None, "Asks for confirmation, does not call tool"),
    ("tell me a joke", None, "No tool"),
    ("ticket", None, "Clarifying question"),
    # Typo / mistyped-command tolerance
    ("wois H@nagarro.com", "#whois -email H@nagarro.com", "typo: missing # and 'h' in whois"),
    ("#whoi H@nagarro.com", "#whois -email H@nagarro.com", "typo: misspelled #whoi"),
    ("whois H@nagarro.com", "#whois -email H@nagarro.com", "missing # and -email flag"),
    ("aplyleave", "#applyleave", "typo: aplyleave -> #applyleave"),
    ("folow ghaya@nagarro.com", "#follow -email ghaya@nagarro.com", "typo: folow -> follow"),
    ("inofice tomorrow", "#inofficetomorrow", "typo: inofice tomorrow"),
]


@pytest.fixture
def live(request):
    if not request.config.getoption("--live"):
        pytest.skip("Use --live to run against the real Nebius API.")
    if not os.environ.get("NEBIUS_API_KEY"):
        pytest.skip("NEBIUS_API_KEY is not set.")


def test_live_all_cases(live):
    passed = 0
    failed = []
    for user_input, expected_cmd, label in LIVE_CASES:
        agent = GingerAgent()
        try:
            agent.chat(user_input)
        except Exception as e:
            failed.append((label, user_input, f"exception: {e}"))
            continue
        got = agent.last_command
        if got == expected_cmd:
            passed += 1
            print(f"[OK]   {label}: {user_input!r} -> {got!r}")
        else:
            failed.append((label, user_input, f"expected {expected_cmd!r}, got {got!r}"))
            print(f"[FAIL] {label}: {user_input!r} -> got {got!r}, expected {expected_cmd!r}")

    print(f"\nLive pass rate: {passed}/{len(LIVE_CASES)}")
    if failed:
        details = "\n".join(f"  - {lbl}: {inp!r} ({reason})" for lbl, inp, reason in failed)
        pytest.fail(f"{len(failed)} live case(s) failed:\n{details}")
