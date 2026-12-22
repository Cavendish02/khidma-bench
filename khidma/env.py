"""Domain environment: a JSON database, tools that read/write it, and rule-based policy checks."""
from __future__ import annotations

import copy
import hashlib
import importlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

DOMAINS = Path(__file__).resolve().parent / "domains"


class ToolError(Exception):
    """Raised by a tool; the message is returned to the agent as the tool result."""


@dataclass
class Tool:
    fn: Callable
    schema: dict
    write: bool = False

    @property
    def name(self) -> str:
        return self.schema["name"]


@dataclass
class Env:
    domain: str
    db: dict
    tools: dict[str, Tool]
    policy: str
    verified_user: str | None = None
    handoff: bool = False
    violations: list[str] = field(default_factory=list)
    log: list[dict] = field(default_factory=list)

    @classmethod
    def load(cls, domain: str) -> "Env":
        mod = importlib.import_module(f"khidma.domains.{domain}.tools")
        base = DOMAINS / domain
        db = json.loads((base / "db.json").read_text(encoding="utf-8"))
        policy = (base / "policy.md").read_text(encoding="utf-8")
        return cls(domain=domain, db=copy.deepcopy(db),
                   tools={t.name: t for t in mod.TOOLS}, policy=policy)

    def tool_schemas(self) -> list[dict]:
        return [{"type": "function", "function": t.schema} for t in self.tools.values()]

    def call(self, name: str, args: dict) -> str:
        entry = {"tool": name, "args": args}
        tool = self.tools.get(name)
        if tool is None:
            out = f"Error: unknown tool {name}"
        else:
            try:
                out = json.dumps(tool.fn(self, **args), ensure_ascii=False)
            except ToolError as e:
                out = f"Error: {e}"
            except TypeError as e:
                out = f"Error: bad arguments ({e})"
        entry["result"] = out
        self.log.append(entry)
        return out

    def violate(self, code: str) -> None:
        if code not in self.violations:
            self.violations.append(code)

    def db_hash(self) -> str:
        return hashlib.sha256(json.dumps(self.db, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def replay(domain: str, actions: list[dict]) -> Env:
    """Run the gold actions on a fresh DB. Every gold action must succeed."""
    env = Env.load(domain)
    for a in actions:
        out = env.call(a["tool"], a.get("args", {}))
        if out.startswith("Error"):
            raise AssertionError(f"gold action failed: {a} -> {out}")
    return env


def make_tool(name: str, desc: str, props: dict, required: list, write: bool = False, fn=None) -> Tool:
    return Tool(fn=fn, write=write, schema={"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": required}})


def transfer_to_human(env: Env, summary: str = "") -> dict:
    env.handoff = True
    return {"status": "transferred"}


TRANSFER = make_tool("transfer_to_human", "تحويل المحادثة لموظف بشري مع ملخص قصير.",
                     {"summary": {"type": "string"}}, ["summary"], fn=transfer_to_human)
