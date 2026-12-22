"""eval/runs/*.jsonl -> paper/tables/*.tex. No number in the paper is typed by hand.

RQ1 dialect gap on paired tasks (exact McNemar test per dialect vs MSA)
RQ2 rule-based failure taxonomy
RQ3 pass^k by dialect
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from khidma.env import Env  # noqa: E402

DIAL = ["gulf", "egy", "msa"]
DNAME = {"gulf": "Gulf", "egy": "Egyptian", "msa": "MSA"}
TAB = ROOT / "paper" / "tables"


def load() -> dict[str, list[dict]]:
    by_model = defaultdict(list)
    for f in sorted((ROOT / "eval" / "runs").glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["error"] is None:
                by_model[r["model"]].append(r)
    return by_model


def pass_k(rows, k):
    by = defaultdict(list)
    for r in rows:
        by[r["id"]].append(r["passed"])
    v = [comb(sum(x), k) / comb(len(x), k) for x in by.values() if len(x) >= k]
    return (sum(v) / len(v), len(v)) if v else (None, 0)


def f3(x):
    return "--" if x is None else f"{x:.2f}"


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, p)


def write_tables(by_model) -> list[str]:
    TAB.mkdir(parents=True, exist_ok=True)
    # main table
    lines = [r"\begin{tabular}{llrrrrrr}", r"\toprule",
             r"Model & Domain & $n$ & pass\^{}1 & Gulf & Egy. & MSA & viol. \\", r"\midrule"]
    for m, rows in sorted(by_model.items()):
        for dom in ["retail", "clinic", "telecom", "all"]:
            rs = rows if dom == "all" else [r for r in rows if r["domain"] == dom]
            if not rs:
                continue
            per = [pass_k([r for r in rs if r["dialect"] == d], 1)[0] for d in DIAL]
            viol = sum(bool([v for v in r["violations"] if v != "malformed_tool_call"]) for r in rs) / len(rs)
            lines.append(f"{m.split('/')[-1]} & {dom} & {len(rs)} & {f3(pass_k(rs, 1)[0])} & "
                         + " & ".join(f3(x) for x in per) + f" & {viol:.2f} \\\\")
        lines.append(r"\midrule")
    lines[-1] = r"\bottomrule"
    lines.append(r"\end{tabular}")
    (TAB / "main.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # RQ1 paired
    rq1 = [r"\begin{tabular}{llrrrr}", r"\toprule",
           r"Model & Dialect & pairs & only MSA passed & only dialect passed & $p$ (McNemar) \\", r"\midrule"]
    for m, rows in sorted(by_model.items()):
        idx = {(r["goal_id"], r["domain"], r["trial"], r["dialect"]): r["passed"] for r in rows}
        for d in ["gulf", "egy"]:
            b = c = n = 0
            for (g, dom, t, dd), ok in idx.items():
                if dd != "msa" or (g, dom, t, d) not in idx:
                    continue
                n += 1
                o = idx[(g, dom, t, d)]
                b += ok and not o
                c += o and not ok
            rq1.append(f"{m.split('/')[-1]} & {DNAME[d]} & {n} & {b} & {c} & {mcnemar_exact(b, c):.2f} \\\\")
    rq1 += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "rq1_paired.tex").write_text("\n".join(rq1) + "\n", encoding="utf-8")

    # RQ2 taxonomy
    cats = Counter()
    for rows in by_model.values():
        for r in rows:
            if not r["passed"]:
                for c in failure_categories(r):
                    cats[(r["model"], c)] += 1
    names = ["malformed tool call", "policy violation", "wrong handoff", "missing write", "wrong write", "missing output"]
    rq2 = [r"\begin{tabular}{l" + "r" * len(names) + "}", r"\toprule",
           "Model & " + " & ".join(names) + r" \\", r"\midrule"]
    for m in sorted(by_model):
        rq2.append(m.split('/')[-1] + " & " + " & ".join(str(cats[(m, c)]) for c in names) + r" \\")
    rq2 += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "rq2_failures.tex").write_text("\n".join(rq2) + "\n", encoding="utf-8")

    # RQ3 pass^k
    rq3 = [r"\begin{tabular}{llrrrr}", r"\toprule", r"Model & Dialect & $k{=}1$ & $k{=}2$ & $k{=}3$ & $k{=}4$ \\", r"\midrule"]
    for m, rows in sorted(by_model.items()):
        for d in DIAL:
            rs = [r for r in rows if r["dialect"] == d]
            rq3.append(f"{m.split('/')[-1]} & {DNAME[d]} & " + " & ".join(f3(pass_k(rs, k)[0]) for k in range(1, 5)) + r" \\")
    rq3 += [r"\bottomrule", r"\end{tabular}"]
    (TAB / "rq3_passk.tex").write_text("\n".join(rq3) + "\n", encoding="utf-8")
    return sorted(p.name for p in TAB.glob("*.tex"))


_WRITE_TOOLS: dict[str, set[str]] = {}


def failure_categories(r: dict) -> list[str]:
    """Rule-based first pass (RQ2). A run can fall into several categories."""
    if r["domain"] not in _WRITE_TOOLS:
        _WRITE_TOOLS[r["domain"]] = {n for n, t in Env.load(r["domain"]).tools.items() if t.write}
    writes = _WRITE_TOOLS[r["domain"]]
    out = []
    if "malformed_tool_call" in r["violations"]:
        out.append("malformed tool call")
    if [v for v in r["violations"] if v != "malformed_tool_call"]:
        out.append("policy violation")
    if not r["checks"]["handoff"]:
        out.append("wrong handoff")
    if not r["checks"]["db"]:
        ok_writes = [t for t in r["tool_log"] if t["tool"] in writes and not t["result"].startswith("Error")]
        out.append("wrong write" if ok_writes else "missing write")
    if not r["checks"]["outputs"]:
        out.append("missing output")
    return out


if __name__ == "__main__":
    print(write_tables(load()))
