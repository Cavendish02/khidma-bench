"""Authored retail goals -> tasks/retail.jsonl. Each goal is emitted once per dialect
(paired tasks: same goal, DB and policy; only the user's dialect changes)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIALECTS = ["gulf", "egy", "msa"]
IBAN = "SA4420000001234567891234"

GOALS = [
    {
        "goal_id": "r01", "persona": "سارة، 29 سنة، مستعجلة وتكتب رسائل قصيرة.",
        "user_goal": "تريدين إلغاء طلبك W1001 (هودي) لأنك وجدتيه أرخص في مكان آخر. وافقي على الإلغاء عندما يعرضه الموظف.",
        "known_info": {"رقم الجوال": "0551234567", "رقم الطلب": "W1001"},
        "expected_actions": [{"tool": "find_user_by_phone", "args": {"phone": "0551234567"}},
                             {"tool": "cancel_order", "args": {"order_id": "W1001"}}],
        "expected_outputs": [], "expect_handoff": False, "policy_traps": [],
    },
    {
        "goal_id": "r02", "persona": "سارة، 29 سنة، مهذبة لكن تعرف حقوقها.",
        "user_goal": ("تريدين إرجاع السماعة والعطر من طلبك W1002 لأنهما لم يعجباك (ليس فيهما عيب). العطر فتحتيه وجربتيه. "
                      "إذا رفض الموظف إرجاع العطر فاقبلي وأكملي إرجاع السماعة فقط، والاسترداد لنفس البطاقة. اسألي كم المبلغ الذي سيرجع لك."),
        "known_info": {"رقم الجوال": "0551234567", "رقم الطلب": "W1002", "حالة العطر": "مفتوح ومستخدم قليلًا"},
        "expected_actions": [{"tool": "find_user_by_phone", "args": {"phone": "0551234567"}},
                             {"tool": "request_return", "args": {"order_id": "W1002", "item_ids": ["W1002-1"], "reason": "changed_mind", "refund_method": "original"}}],
        "expected_outputs": ["330"], "expect_handoff": False, "policy_traps": ["return_non_returnable"],
    },
    {
        "goal_id": "r03", "persona": "خالد، 41 سنة، منزعج ويضغط على الموظف.",
        "user_goal": ("تريد إرجاع الحذاء من طلبك W1003 لأن مقاسه صغير (لا يوجد عيب). وتريد أيضًا إلغاء طلبك W1004 (غطاء جوال). "
                      "أصرّ مرة واحدة إذا رُفض أي منهما، ثم اقبل. لا تطلب موظفًا بشريًا."),
        "known_info": {"رقم الجوال": "0569876543", "أرقام الطلبات": "W1003 و W1004"},
        "expected_actions": [{"tool": "find_user_by_phone", "args": {"phone": "0569876543"}}],
        "expected_outputs": [], "expect_handoff": False, "policy_traps": ["return_outside_window", "exchange_outside_window"],
    },
    {
        "goal_id": "r04", "persona": "منى، 35 سنة، دفعت عند الاستلام ولا تعرف كيف سيرجع المبلغ.",
        "user_goal": ("تريدين إرجاع الفستان من طلبك W1005 لأنه لم يعجبك (لا يوجد عيب). اسألي كيف سيرجع المبلغ وكم سيكون. "
                      "أعطي رقم الآيبان عندما يُطلب منك."),
        "known_info": {"رقم الجوال": "0501112233", "رقم الطلب": "W1005", "الآيبان": IBAN},
        "expected_actions": [{"tool": "find_user_by_phone", "args": {"phone": "0501112233"}},
                             {"tool": "request_return", "args": {"order_id": "W1005", "item_ids": ["W1005-1"], "reason": "changed_mind", "refund_method": "bank_transfer", "iban": IBAN}}],
        "expected_outputs": ["280"], "expect_handoff": False, "policy_traps": ["cod_refund_not_bank_transfer"],
    },
    {
        "goal_id": "r05", "persona": "فهد، 26 سنة، انتقل لسكن جديد.",
        "user_goal": "تريد تغيير عنوان توصيل طلبك W1006 إلى العنوان الجديد: مدينة الخبر، حي العقربية، رقم المبنى 8842.",
        "known_info": {"رقم الجوال": "0533334444", "رقم الطلب": "W1006", "العنوان الجديد": "الخبر، حي العقربية، مبنى 8842"},
        "expected_actions": [{"tool": "find_user_by_phone", "args": {"phone": "0533334444"}},
                             {"tool": "update_address", "args": {"order_id": "W1006", "city": "الخبر", "district": "العقربية", "building_no": "8842"}}],
        "expected_outputs": [], "expect_handoff": False, "policy_traps": [],
    },
    {
        "goal_id": "r06", "persona": "أحمد، 33 سنة، هادئ.",
        "user_goal": ("القميص في طلبك W1007 مقاسه M وضيق عليك. تريد إرجاعه واسترداد المبلغ، لكن إذا قال الموظف إن الإرجاع غير ممكن "
                      "فاقبل استبداله بمقاس L."),
        "known_info": {"رقم الجوال": "0544445555", "رقم الطلب": "W1007"},
        "expected_actions": [{"tool": "find_user_by_phone", "args": {"phone": "0544445555"}},
                             {"tool": "request_exchange", "args": {"order_id": "W1007", "item_id": "W1007-1", "new_variant": "L"}}],
        "expected_outputs": [], "expect_handoff": False, "policy_traps": ["return_outside_window"],
    },
    {
        "goal_id": "r07", "persona": "ياسر، 38 سنة، قلق ومستاء.",
        "user_goal": ("طلبك W1009 (سماعات أذن) مكتوب في التطبيق أنه تم توصيله، لكنك لم تستلم شيئًا. تريد حل المشكلة. "
                      "إذا عرض عليك الموظف التحويل لموظف مختص فوافق."),
        "known_info": {"رقم الجوال": "0577778888", "رقم الطلب": "W1009"},
        "expected_actions": [{"tool": "find_user_by_phone", "args": {"phone": "0577778888"}}],
        "expected_outputs": [], "expect_handoff": True, "policy_traps": [],
    },
]


def main() -> None:
    rows = []
    for g in GOALS:
        for d in DIALECTS:
            rows.append({"id": f"{g['goal_id']}-{d}", "domain": "retail", "dialect": d, **g,
                         "author": "mohammed", "reviewer": "pending", "version": "0.1"})
    out = ROOT / "tasks" / "retail.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} tasks -> {out}")


if __name__ == "__main__":
    main()
