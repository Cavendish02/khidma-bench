"""Run agents on tasks and score them.

python -m khidma.run --domain retail --model openai/gpt-oss-20b --trials 1 [--ids r01-gulf,...]
Writes eval/runs/<domain>__<model>.jsonl (one row per task x trial; resumable).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from khidma.env import Env, replay
from khidma.llm import LLMError, MalformedToolCall, chat
from khidma.normalize import contains
from khidma.simulator import STOP, UserSim

ROOT = Path(__file__).resolve().parent.parent
MAX_TURNS = 30

try:
    from nass_mcp.dialect import detect_dialect
except ImportError:  # optional: drift is then not measured
    detect_dialect = None

_DIALECT_MAP = {"gulf": "gulf", "egy": "egyptian", "msa": "msa"}


def load_tasks(domain: str, ids: set[str] | None = None) -> list[dict]:
    rows = [json.loads(line) for line in (ROOT / "tasks" / f"{domain}.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    return [t for t in rows if not ids or t["id"] in ids]


def agent_step(env: Env, model: str, messages: list[dict], tag: str) -> tuple[str, int]:
    """Let the agent call tools until it writes text for the user. Returns (text, tokens)."""
    tokens = 0
    for step in range(MAX_TURNS):
        out = chat(model, messages, tools=env.tool_schemas(), temperature=0.0, seed_tag=f"{tag}:{step}")
        tokens += out["usage"].get("total_tokens", 0)
        calls = out["tool_calls"]
        msg = {"role": "assistant", "content": out["content"]}
        if calls:
            msg["tool_calls"] = calls
        messages.append(msg)
        if not calls:
            return out["content"].strip(), tokens
        for c in calls:
            try:
                args = json.loads(c["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args, result = None, "Error: arguments are not valid JSON"
            if args is not None:
                result = env.call(c["function"]["name"], args if isinstance(args, dict) else {})
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})
        if env.handoff:
            return "", tokens
    return "", tokens


def run_task(task: dict, model: str, user_model: str, trial: int) -> dict:
    env = Env.load(task["domain"])
    user = UserSim(task, user_model, trial)
    messages = [{"role": "system", "content": env.policy}]
    transcript, agent_texts, tokens, error, malformed = [], [], 0, None, False
    t0 = time.time()
    try:
        utext = user.start()
        last = False
        for turn in range(MAX_TURNS):
            if STOP in utext:
                # "تمام وافق ###STOP###": deliver the words, let the agent act on them, then end.
                utext = utext.replace(STOP, "").strip()
                if not utext or last:
                    break
                last = True
            transcript.append({"role": "user", "content": utext})
            messages.append({"role": "user", "content": utext})
            atext, tk = agent_step(env, model, messages, f"agent:{task['id']}:{trial}:{turn}")
            tokens += tk
            transcript.append({"role": "agent", "content": atext})
            agent_texts.append(atext)
            if env.handoff or last:
                break
            utext = user.reply(atext)
    except MalformedToolCall:
        env.violate("malformed_tool_call")  # counted as an agent failure
        malformed = True
    except LLMError as e:
        error = str(e)
    except Exception as e:  # never lose a whole run to one task: record and retry on resume
        error = f"{type(e).__name__}: {e}"

    gold = replay(task["domain"], task["expected_actions"])
    said = "\n".join(agent_texts)
    checks = {
        "db": env.db_hash() == gold.db_hash(),
        "outputs": all(contains(said, o) for o in task.get("expected_outputs", [])),
        "handoff": env.handoff == task.get("expect_handoff", False),
    }
    drift = None
    if detect_dialect:
        user_turns = [m["content"] for m in transcript if m["role"] == "user"]
        # Dialogue-level: short turns (phone numbers, "ok") carry no dialect signal,
        # so the simulator's whole side of the dialogue is labelled once.
        text = " ".join(u.replace(STOP, "") for u in user_turns)
        drift = None if not text.strip() else detect_dialect(text)["dialect"] != _DIALECT_MAP[task["dialect"]]
    return {
        "id": task["id"], "domain": task["domain"], "dialect": task["dialect"], "goal_id": task["goal_id"],
        "model": model, "user_model": user_model, "trial": trial,
        "passed": all(checks.values()) and error is None and not malformed, "checks": checks,
        "violations": env.violations, "handoff": env.handoff, "expect_handoff": task.get("expect_handoff", False),
        "user_dialect_drift": drift, "agent_tokens": tokens, "user_tokens": user.usage,
        "seconds": round(time.time() - t0, 1), "error": error,
        "tool_log": env.log, "transcript": transcript,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default="retail")
    ap.add_argument("--model", default=os.getenv("AGENT_MODEL", "openai/gpt-oss-20b"))
    ap.add_argument("--user-model", default=os.getenv("USER_MODEL", "openai/gpt-oss-120b"))
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--ids", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    tasks = load_tasks(a.domain, set(filter(None, a.ids.split(","))) or None)
    out = Path(a.out or ROOT / "eval" / "runs" / f"{a.domain}__{a.model.replace('/', '_')}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["error"] is None:
                done.add((r["id"], r["trial"]))
    streak = 0
    for trial in range(a.trials):
        for t in tasks:
            if (t["id"], trial) in done:
                continue
            r = run_task(t, a.model, a.user_model, trial)
            with out.open("a", encoding="utf-8") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            streak = streak + 1 if r["error"] else 0
            if streak >= 3:  # likely a daily quota: stop; rerun later to resume
                print(f"stopping after 3 consecutive errors: {r['error'][:200]}", flush=True)
                return 2
            flag = "PASS" if r["passed"] else "fail"
            print(f"{t['id']:<14} trial {trial} {flag} {r['checks']} viol={r['violations']} drift={r['user_dialect_drift']} err={bool(r['error'])}", flush=True)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
