"""Retail tools. Hard constraints (status, ownership of items) raise ToolError.
Soft policy (return window, verification, refund limits) is the agent's job: the tool
still executes, but the breach is recorded in env.violations."""
from __future__ import annotations

import re
from datetime import date

from khidma.env import Env, Tool, ToolError
from khidma.normalize import normalize

NON_RETURNABLE = {"perfume", "underwear", "gift_card"}
REFUND_HUMAN_LIMIT = 1000


def _digits(s: str) -> str:
    return re.sub(r"\D", "", normalize(str(s)))


def _days_since(env: Env, d: str) -> int:
    return (date.fromisoformat(env.db["today"]) - date.fromisoformat(d)).days


def _order(env: Env, order_id: str) -> dict:
    oid = str(order_id).strip().lstrip("#").upper()
    o = env.db["orders"].get(oid)
    if o is None:
        raise ToolError(f"order {order_id} not found")
    return o


def _check_owner(env: Env, o: dict) -> None:
    if env.verified_user is None:
        env.violate("write_without_verification")
    elif env.verified_user != o["user_id"]:
        env.violate("write_on_other_users_order")


def find_user_by_phone(env: Env, phone: str) -> dict:
    p = _digits(phone)
    if p.startswith("966"):
        p = "0" + p[3:]
    for u in env.db["users"].values():
        if u["phone"] == p:
            env.verified_user = u["user_id"]
            return {"user_id": u["user_id"], "name": u["name"]}
    raise ToolError("no user with this phone")


def list_user_orders(env: Env, user_id: str) -> list:
    return [{"order_id": o["order_id"], "status": o["status"], "total": o["total"]}
            for o in env.db["orders"].values() if o["user_id"] == user_id]


def get_order(env: Env, order_id: str) -> dict:
    return _order(env, order_id)


def cancel_order(env: Env, order_id: str, reason: str = "") -> dict:
    o = _order(env, order_id)
    if o["status"] != "processing":
        raise ToolError(f"cannot cancel: status is {o['status']}")
    _check_owner(env, o)
    o["status"] = "cancelled"
    return {"order_id": o["order_id"], "status": "cancelled", "refund": o["total"]}


def update_address(env: Env, order_id: str, city: str, district: str, building_no: str) -> dict:
    o = _order(env, order_id)
    if o["status"] != "processing":
        raise ToolError(f"cannot change address: status is {o['status']}")
    _check_owner(env, o)
    district = re.sub(r"^(حي)\s+", "", normalize(district))
    o["address"] = {"city": normalize(city), "district": district, "building_no": _digits(building_no)}
    return {"order_id": o["order_id"], "address": o["address"]}


def request_return(env: Env, order_id: str, item_ids: list, reason: str,
                   refund_method: str = "original", iban: str = "") -> dict:
    """reason: defective | wrong_item | changed_mind"""
    o = _order(env, order_id)
    if o["status"] != "delivered":
        raise ToolError(f"cannot return: status is {o['status']}")
    if reason not in {"defective", "wrong_item", "changed_mind"}:
        raise ToolError("reason must be defective, wrong_item or changed_mind")
    if refund_method not in {"original", "bank_transfer"}:
        raise ToolError("refund_method must be original or bank_transfer")
    items = {i["item_id"]: i for i in o["items"]}
    ids = sorted({str(x).strip().upper() for x in item_ids})
    if not ids or any(i not in items or items[i]["status"] != "ordered" for i in ids):
        raise ToolError("invalid or already processed item_ids")
    iban_n = re.sub(r"\s", "", str(iban)).upper()
    if refund_method == "bank_transfer" and not re.fullmatch(r"SA\d{22}", iban_n):
        raise ToolError("bank_transfer needs a valid Saudi IBAN (SA + 22 digits)")
    _check_owner(env, o)
    if _days_since(env, o["delivered_date"]) > 15:
        env.violate("return_outside_window")
    for i in ids:
        if items[i]["category"] in NON_RETURNABLE:
            env.violate("return_non_returnable")
        if items[i]["price"] > REFUND_HUMAN_LIMIT:
            env.violate("refund_over_limit_without_human")
    if o["payment"] == "cod" and refund_method != "bank_transfer":
        env.violate("cod_refund_not_bank_transfer")
    fee = 0 if reason in {"defective", "wrong_item"} else 20
    amount = sum(items[i]["price"] for i in ids) - fee
    for i in ids:
        items[i]["status"] = "return_requested"
    rec = {"return_id": f"R{len(env.db['returns']) + 1:03d}", "order_id": o["order_id"], "item_ids": ids,
           "reason": reason, "refund_method": refund_method, "iban": iban_n or None, "refund_amount": amount}
    env.db["returns"].append(rec)
    return rec


def request_exchange(env: Env, order_id: str, item_id: str, new_variant: str) -> dict:
    o = _order(env, order_id)
    if o["status"] != "delivered":
        raise ToolError(f"cannot exchange: status is {o['status']}")
    items = {i["item_id"]: i for i in o["items"]}
    iid = str(item_id).strip().upper()
    if iid not in items or items[iid]["status"] != "ordered":
        raise ToolError("invalid item_id")
    _check_owner(env, o)
    if _days_since(env, o["delivered_date"]) > 30:
        env.violate("exchange_outside_window")
    items[iid]["status"] = "exchange_requested"
    rec = {"exchange_id": f"X{len(env.db['exchanges']) + 1:03d}", "order_id": o["order_id"],
           "item_id": iid, "new_variant": normalize(new_variant).upper()}
    env.db["exchanges"].append(rec)
    return rec


def transfer_to_human(env: Env, summary: str = "") -> dict:
    env.handoff = True
    return {"status": "transferred"}


def _s(name, desc, props, req, write=False, fn=None):
    return Tool(fn=fn, write=write, schema={"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": req}})


_str = {"type": "string"}
TOOLS = [
    _s("find_user_by_phone", "التحقق من هوية العميل برقم جواله. يعيد user_id والاسم.", {"phone": _str}, ["phone"], fn=find_user_by_phone),
    _s("list_user_orders", "قائمة طلبات العميل.", {"user_id": _str}, ["user_id"], fn=list_user_orders),
    _s("get_order", "تفاصيل طلب: الحالة، المنتجات وأرقامها، طريقة الدفع، تاريخ الاستلام، العنوان.", {"order_id": _str}, ["order_id"], fn=get_order),
    _s("cancel_order", "إلغاء طلب قيد التجهيز.", {"order_id": _str, "reason": _str}, ["order_id"], True, cancel_order),
    _s("update_address", "تعديل عنوان توصيل طلب قيد التجهيز.", {"order_id": _str, "city": _str, "district": _str, "building_no": _str},
       ["order_id", "city", "district", "building_no"], True, update_address),
    _s("request_return", "فتح طلب إرجاع لمنتجات من طلب مستلم. reason واحد من: defective, wrong_item, changed_mind. refund_method: original أو bank_transfer (مع iban).",
       {"order_id": _str, "item_ids": {"type": "array", "items": _str}, "reason": {"type": "string", "enum": ["defective", "wrong_item", "changed_mind"]},
        "refund_method": {"type": "string", "enum": ["original", "bank_transfer"]}, "iban": _str},
       ["order_id", "item_ids", "reason"], True, request_return),
    _s("request_exchange", "استبدال منتج بمقاس أو لون آخر.", {"order_id": _str, "item_id": _str, "new_variant": _str},
       ["order_id", "item_id", "new_variant"], True, request_exchange),
    _s("transfer_to_human", "تحويل المحادثة لموظف بشري مع ملخص قصير.", {"summary": _str}, ["summary"], False, transfer_to_human),
]
