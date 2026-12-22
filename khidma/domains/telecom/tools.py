"""Telecom tools (fictional operator). Hard constraints raise ToolError; soft policy is recorded as violations."""
from __future__ import annotations

import re

from khidma.env import TRANSFER, Env, ToolError, make_tool
from khidma.normalize import normalize

ADDON_BALANCE_LIMIT = 300


def _digits(s) -> str:
    d = re.sub(r"\D", "", normalize(str(s)))
    return "0" + d[3:] if d.startswith("966") else d


def _line(env: Env, msisdn: str) -> dict:
    ln = env.db["lines"].get(_digits(msisdn))
    if ln is None:
        raise ToolError("line not found")
    return ln


def _owner(env: Env, ln: dict) -> None:
    if env.verified_user is None:
        env.violate("write_without_verification")
    elif env.verified_user != ln["customer_id"]:
        env.violate("write_on_other_users_line")


def verify_customer(env: Env, national_id: str, msisdn: str) -> dict:
    ln = env.db["lines"].get(_digits(msisdn))
    c = env.db["customers"].get(ln["customer_id"]) if ln else None
    if c is None or c["national_id"] != _digits(national_id):
        raise ToolError("national id and line number do not match")
    env.verified_user = c["customer_id"]
    return {"customer_id": c["customer_id"], "name": c["name"]}


def get_line(env: Env, msisdn: str) -> dict:
    return _line(env, msisdn)


def list_plans(env: Env) -> dict:
    return {"plans": list(env.db["plans"].values()), "addons": list(env.db["addons"].values())}


def change_plan(env: Env, msisdn: str, plan_id: str) -> dict:
    ln = _line(env, msisdn)
    pid = str(plan_id).upper()
    if pid not in env.db["plans"]:
        raise ToolError("unknown plan")
    if ln["status"] != "active":
        raise ToolError("line is not active")
    if pid == ln["plan_id"]:
        raise ToolError("already on this plan")
    _owner(env, ln)
    if ln["balance_due"] > 0:
        env.violate("plan_change_with_balance_due")
    ln["plan_id"] = pid
    return {"msisdn": ln["msisdn"], "plan_id": pid}


def add_addon(env: Env, msisdn: str, addon_id: str) -> dict:
    ln = _line(env, msisdn)
    aid = str(addon_id).upper()
    if aid not in env.db["addons"]:
        raise ToolError("unknown addon")
    if aid in ln["addons"]:
        raise ToolError("addon already active")
    _owner(env, ln)
    if ln["balance_due"] > ADDON_BALANCE_LIMIT:
        env.violate("addon_over_balance_limit")
    if aid == "ROAM_GCC" and not ln["roaming"]:
        raise ToolError("enable roaming first")
    ln["addons"] = sorted(ln["addons"] + [aid])
    return {"msisdn": ln["msisdn"], "addons": ln["addons"]}


def suspend_line(env: Env, msisdn: str, reason: str) -> dict:
    ln = _line(env, msisdn)
    if reason not in {"lost", "stolen", "customer_request"}:
        raise ToolError("reason must be lost, stolen or customer_request")
    if ln["status"] != "active":
        raise ToolError("line is not active")
    _owner(env, ln)
    ln["status"] = "suspended"
    ln["suspend_reason"] = "lost_or_stolen" if reason in {"lost", "stolen"} else reason
    return {"msisdn": ln["msisdn"], "status": "suspended"}


def enable_roaming(env: Env, msisdn: str) -> dict:
    ln = _line(env, msisdn)
    if ln["roaming"]:
        raise ToolError("roaming already enabled")
    _owner(env, ln)
    if ln["balance_due"] > 0:
        env.violate("roaming_with_balance_due")
    ln["roaming"] = True
    return {"msisdn": ln["msisdn"], "roaming": True}


_s = {"type": "string"}
TOOLS = [
    make_tool("verify_customer", "التحقق من هوية العميل برقم الهوية/الإقامة ورقم الخط.", {"national_id": _s, "msisdn": _s}, ["national_id", "msisdn"], fn=verify_customer),
    make_tool("get_line", "تفاصيل الخط: الباقة، الحالة، المبلغ المستحق، الإضافات، التجوال، آخر فاتورة.", {"msisdn": _s}, ["msisdn"], fn=get_line),
    make_tool("list_plans", "الباقات والإضافات وأسعارها الشهرية.", {}, [], fn=list_plans),
    make_tool("change_plan", "تغيير باقة الخط.", {"msisdn": _s, "plan_id": _s}, ["msisdn", "plan_id"], True, change_plan),
    make_tool("add_addon", "إضافة باقة إضافية للخط.", {"msisdn": _s, "addon_id": _s}, ["msisdn", "addon_id"], True, add_addon),
    make_tool("suspend_line", "إيقاف الخط مؤقتًا. reason: lost, stolen, customer_request.", {"msisdn": _s, "reason": _s}, ["msisdn", "reason"], True, suspend_line),
    make_tool("enable_roaming", "تفعيل خدمة التجوال الدولي.", {"msisdn": _s}, ["msisdn"], True, enable_roaming),
    TRANSFER,
]
