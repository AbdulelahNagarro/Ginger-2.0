"""Single source of truth for all Ginger tools.

TOOL_SCHEMAS: list of OpenAI-format function definitions sent to the LLM.
COMMAND_BUILDERS: dict mapping tool name -> function(args) -> Ginger command string.
"""

from typing import Callable, Dict, List, Any


TOOL_SCHEMAS: List[Dict[str, Any]] = [
    # --- Time, attendance, leave ---
    {
        "type": "function",
        "function": {
            "name": "log_attendance",
            "description": (
                "DEFAULT timesheet action. Use whenever the user mentions 'timesheet' "
                "(including typos like 'timeshet', 'tiimsheet') WITHOUT explicitly asking "
                "to view, list, add a task to, or delete entries. This opens Ginger's "
                "'Fill Timesheet' form for today or any past day (not future) where the "
                "user picks task, date, hours, location, and submits. "
                "Trigger phrases: bare 'timesheet', 'timeshet', 'fill timesheet', "
                "'log my hours', 'submit attendance', 'enter my time', 'fill my timesheet "
                "for today', 'submit timesheet', 'تايم شيت', 'تسجيل دوامي', 'دوامي'. "
                "If in doubt between this and manage_timesheet, prefer this one."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_timesheet",
            "description": (
                "Use ONLY when the user EXPLICITLY asks to view, list, add a task to, "
                "or delete entries from their timesheet. Requires an explicit verb: "
                "'show'/'view'/'see' my timesheet → option=show; "
                "'older entries'/'previous weeks'/'show more' → option=showmore; "
                "'add a task'/'add entry' → option=addtask; "
                "'delete'/'remove an entry' → option=delete. "
                "Do NOT use this for a bare 'timesheet' mention — that's log_attendance."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "option": {
                        "type": "string",
                        "enum": ["show", "showmore", "addtask", "delete"],
                        "description": "Which timesheet sub-action to take.",
                    }
                },
                "required": ["option"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "apply_leave",
            "description": "User wants to apply for leave / vacation / time off.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "inoffice_status",
            "description": (
                "User wants to check, set, view more details about, or delete their in-office status. "
                "Use 'set' when the user just wants to update or check their current status, "
                "'more' for more details, 'delete' to remove it."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "option": {
                        "type": "string",
                        "enum": ["set", "more", "delete"],
                    }
                },
                "required": ["option"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "inoffice_tomorrow",
            "description": "User declares whether they will be in the office tomorrow.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    # --- Personal info & profile ---
    {
        "type": "function",
        "function": {
            "name": "view_profile",
            "description": "View or update profile information.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_my_info",
            "description": (
                "Update personal info. Has 3 sub-sections: 'basicdetails', "
                "'relationshipdeclaration', 'emergencycontactdetails'. "
                "If the user did not specify which one, ASK them first; do not guess."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "section": {
                        "type": "string",
                        "enum": [
                            "basicdetails",
                            "relationshipdeclaration",
                            "emergencycontactdetails",
                        ],
                    }
                },
                "required": ["section"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "travel_pref",
            "description": "Update or check travel preferences.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "submit_resignation",
            "description": (
                "Submit resignation. SENSITIVE: only call after the user has explicitly "
                "confirmed they want to proceed. Always confirm first in a prior turn."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    # --- People & networking ---
    {
        "type": "function",
        "function": {
            "name": "whois",
            "description": "Look up a colleague by their email address.",
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {
                        "type": "string",
                        "description": "Colleague's work email address.",
                    }
                },
                "required": ["email"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "follow_user",
            "description": "Follow a colleague by their email address.",
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {"type": "string"},
                },
                "required": ["email"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "unfollow_user",
            "description": "Unfollow a colleague by their email address.",
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {"type": "string"},
                },
                "required": ["email"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_following",
            "description": "Show the list of people the user follows.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "connect",
            "description": "Create connections within the organization.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    # --- Skills, ACE, learning, knowledge ---
    {
        "type": "function",
        "function": {
            "name": "skills",
            "description": (
                "Project the user's own skills, or endorse a colleague's skills. "
                "Use 'projectskills' for the user's own skills, 'endorseskills' to endorse a colleague."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "option": {
                        "type": "string",
                        "enum": ["projectskills", "endorseskills"],
                    }
                },
                "required": ["option"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ace",
            "description": (
                "Show ACE contributions or reviews. 'contributor' for the user's contributions, "
                "'reviewer' for review activity."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "option": {
                        "type": "string",
                        "enum": ["contributor", "reviewer"],
                    }
                },
                "required": ["option"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "enter_kms",
            "description": "Enter knowledge management system content.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lsd_subscribe",
            "description": "Subscribe to LSD (Learning & Skill Development).",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sap_subscribe",
            "description": "Subscribe to SAP communities.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    # --- Projects ---
    {
        "type": "function",
        "function": {
            "name": "milestone",
            "description": "Track or update project milestones.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "project",
            "description": (
                "Update project info or tags. Use 'updateinfo' for general project info, "
                "'updatetags' for project tags."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "option": {
                        "type": "string",
                        "enum": ["updateinfo", "updatetags"],
                    }
                },
                "required": ["option"],
            },
        },
    },
    # --- Tickets (button flow) ---
    {
        "type": "function",
        "function": {
            "name": "raise_ticket",
            "description": (
                "User wants to either open a new support ticket OR manage/check existing tickets. "
                "Do NOT try to choose between them — Ginger will show two buttons after this command "
                "and the user picks. Call this tool for any ticket-related request that is clearly "
                "about tickets (broken laptop, IT issue, manage my tickets, etc.)."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


def _cmd_log_attendance(_args: Dict[str, Any]) -> str:
    return "#timesheet"


def _cmd_manage_timesheet(args: Dict[str, Any]) -> str:
    return f"#timesheet --{args['option']}"


def _cmd_apply_leave(_args: Dict[str, Any]) -> str:
    return "#applyleave"


def _cmd_inoffice_status(args: Dict[str, Any]) -> str:
    option = args["option"]
    if option == "set":
        return "#inoffice"
    return f"#inoffice --{option}"


def _cmd_inoffice_tomorrow(_args: Dict[str, Any]) -> str:
    return "#inofficetomorrow"


def _cmd_view_profile(_args: Dict[str, Any]) -> str:
    return "#profile"


def _cmd_update_my_info(args: Dict[str, Any]) -> str:
    return f"#updatemyinfo --{args['section']}"


def _cmd_travel_pref(_args: Dict[str, Any]) -> str:
    return "#travelpref"


def _cmd_submit_resignation(_args: Dict[str, Any]) -> str:
    return "#submitmyresignation"


def _cmd_whois(args: Dict[str, Any]) -> str:
    return f"#whois -email {args['email']}"


def _cmd_follow_user(args: Dict[str, Any]) -> str:
    return f"#follow -email {args['email']}"


def _cmd_unfollow_user(args: Dict[str, Any]) -> str:
    return f"#unfollow -email {args['email']}"


def _cmd_list_following(_args: Dict[str, Any]) -> str:
    return "#follow --list"


def _cmd_connect(_args: Dict[str, Any]) -> str:
    return "#connect"


def _cmd_skills(args: Dict[str, Any]) -> str:
    return f"#skills --{args['option']}"


def _cmd_ace(args: Dict[str, Any]) -> str:
    return f"#ace --{args['option']}"


def _cmd_enter_kms(_args: Dict[str, Any]) -> str:
    return "#entermykms"


def _cmd_lsd_subscribe(_args: Dict[str, Any]) -> str:
    return "#lsd --subscribe"


def _cmd_sap_subscribe(_args: Dict[str, Any]) -> str:
    return "#sapcommunities --subscribe"


def _cmd_milestone(_args: Dict[str, Any]) -> str:
    return "#milestone"


def _cmd_project(args: Dict[str, Any]) -> str:
    return f"#project --{args['option']}"


def _cmd_raise_ticket(_args: Dict[str, Any]) -> str:
    return "raise a ticket"


COMMAND_BUILDERS: Dict[str, Callable[[Dict[str, Any]], str]] = {
    "log_attendance": _cmd_log_attendance,
    "manage_timesheet": _cmd_manage_timesheet,
    "apply_leave": _cmd_apply_leave,
    "inoffice_status": _cmd_inoffice_status,
    "inoffice_tomorrow": _cmd_inoffice_tomorrow,
    "view_profile": _cmd_view_profile,
    "update_my_info": _cmd_update_my_info,
    "travel_pref": _cmd_travel_pref,
    "submit_resignation": _cmd_submit_resignation,
    "whois": _cmd_whois,
    "follow_user": _cmd_follow_user,
    "unfollow_user": _cmd_unfollow_user,
    "list_following": _cmd_list_following,
    "connect": _cmd_connect,
    "skills": _cmd_skills,
    "ace": _cmd_ace,
    "enter_kms": _cmd_enter_kms,
    "lsd_subscribe": _cmd_lsd_subscribe,
    "sap_subscribe": _cmd_sap_subscribe,
    "milestone": _cmd_milestone,
    "project": _cmd_project,
    "raise_ticket": _cmd_raise_ticket,
}


BUTTON_FLOW_TOOLS = {"log_attendance", "raise_ticket"}


def build_command(tool_name: str, args: Dict[str, Any]) -> str:
    if tool_name not in COMMAND_BUILDERS:
        raise ValueError(f"Unknown tool: {tool_name}")
    return COMMAND_BUILDERS[tool_name](args or {})
