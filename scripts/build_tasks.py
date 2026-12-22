"""Authored goals (scripts/goals_<domain>.py) -> tasks/<domain>.jsonl.
Each goal is emitted once per dialect: paired tasks share goal, DB and policy; only the user's dialect changes."""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
DIALECTS = ["gulf", "egy", "msa"]
DOMAINS = ["retail", "clinic", "telecom"]


def main() -> None:
    for dom in DOMAINS:
        goals = importlib.import_module(f"goals_{dom}").GOALS
        rows = [{"id": f"{g['goal_id']}-{d}", "domain": dom, "dialect": d, **g,
                 "author": "mohammed", "reviewer": "pending", "version": "0.2"} for g in goals for d in DIALECTS]
        out = ROOT / "tasks" / f"{dom}.jsonl"
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(f"{dom}: {len(rows)} tasks")


if __name__ == "__main__":
    main()
