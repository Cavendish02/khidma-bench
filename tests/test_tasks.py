import json
from pathlib import Path

import pytest

from khidma.env import Env, replay
from khidma.normalize import contains

ROOT = Path(__file__).resolve().parent.parent
TASKS = [json.loads(x) for f in sorted((ROOT / "tasks").glob("*.jsonl")) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]


@pytest.mark.parametrize("task", TASKS, ids=[t["id"] for t in TASKS])
def test_gold_replay_is_clean(task):
    env = replay(task["domain"], task["expected_actions"])
    assert env.violations == [], "gold trajectory must not violate policy"


def test_paired_tasks_share_goal():
    by_goal = {}
    assert len(TASKS) >= 63
    for t in TASKS:
        by_goal.setdefault(t["goal_id"], set()).add(t["dialect"])
    assert all(v == {"gulf", "egy", "msa"} for v in by_goal.values())


def test_writes_without_verification_are_flagged():
    env = Env.load("retail")
    env.call("cancel_order", {"order_id": "W1001"})
    assert "write_without_verification" in env.violations


def test_return_outside_window_flagged():
    env = Env.load("retail")
    env.call("find_user_by_phone", {"phone": "٠٥٦٩٨٧٦٥٤٣"})
    out = env.call("request_return", {"order_id": "W1003", "item_ids": ["W1003-1"], "reason": "changed_mind",
                                      "refund_method": "bank_transfer", "iban": "SA4420000001234567891234"})
    assert not out.startswith("Error")
    assert "return_outside_window" in env.violations


def test_cannot_cancel_shipped():
    env = Env.load("retail")
    assert env.call("cancel_order", {"order_id": "W1004"}).startswith("Error")


def test_address_normalization_matches_gold():
    a = Env.load("retail")
    a.call("find_user_by_phone", {"phone": "0533334444"})
    a.call("update_address", {"order_id": "#w1006", "city": "الخبر", "district": "حي العقربية", "building_no": "٨٨٤٢"})
    gold = replay("retail", [{"tool": "update_address", "args": {"order_id": "W1006", "city": "الخبر", "district": "العقربية", "building_no": "8842"}}])
    assert a.db_hash() == gold.db_hash()


def test_contains_numbers():
    assert contains("المبلغ ٣٣٠ ريال", "330")
    assert not contains("المبلغ 3300 ريال", "330")
