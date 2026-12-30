"""Agent orchestration: explicit state, tools, memory, human-in-the-loop.

Deterministic planner (no LLM key needed) so the orchestration mechanics —
state transitions, tool routing, approval gates, persistence, tracing — are
fully testable offline. Swap `plan()` for an LLM planner in production.
"""
from __future__ import annotations
import ast, json, operator, re
from dataclasses import dataclass, field, asdict
from pathlib import Path

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}

def safe_calculate(expr: str) -> float:
    """AST-whitelisted arithmetic — never eval()."""
    def ev(node):
        if isinstance(node, ast.Expression): return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)): return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS: return OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS: return OPS[type(node.op)](ev(node.operand))
        raise ValueError(f"disallowed expression: {expr!r}")
    return ev(ast.parse(expr, mode="eval"))

KNOWLEDGE = {
    "replica": "Replica is a campus print-ordering platform (pre-launch pilot).",
    "realcheck": "RealCheck is a multi-agent real-estate trust-scoring system.",
    "pcu": "Pimpri Chinchwad University is in Pune, Maharashtra.",
}

@dataclass
class State:
    goal: str
    status: str = "planning"          # planning|awaiting_approval|running|done|rejected|failed
    plan: list = field(default_factory=list)
    step: int = 0
    memory: dict = field(default_factory=dict)
    trace: list = field(default_factory=list)
    result: str = ""

class Orchestrator:
    """Tools declare whether they need human approval before running."""
    def __init__(self, approve=None):
        self.approve = approve or (lambda action: False)  # default: deny risky
        self.tools = {
            "calculate": (lambda a: str(safe_calculate(a["expr"])), False),
            "lookup": (lambda a: KNOWLEDGE.get(a["key"].lower(), "not found"), False),
            "remember": (self._remember, False),
            "send_message": (lambda a: f"sent: {a['text']}", True),   # risky -> HITL
            "delete": (lambda a: f"deleted: {a['target']}", True),    # risky -> HITL
        }
        self._state = None

    def _remember(self, args):
        self._state.memory[args["key"]] = args["value"]
        return f"remembered {args['key']}"

    def plan(self, goal: str) -> list[dict]:
        g = goal.lower()
        steps = []
        m = re.search(r"calculate ([\d\.\+\-\*/\(\) ]+)", g)
        if m: steps.append({"tool": "calculate", "args": {"expr": m.group(1).strip()}})
        for key in KNOWLEDGE:
            if key in g: steps.append({"tool": "lookup", "args": {"key": key}})
        m = re.search(r"remember (\w+)=(.+)", goal)
        if m: steps.append({"tool": "remember", "args": {"key": m.group(1), "value": m.group(2).strip()}})
        m = re.search(r"send (.+)", goal, re.I)
        if m: steps.append({"tool": "send_message", "args": {"text": m.group(1).strip()}})
        m = re.search(r"delete (.+)", goal, re.I)
        if m: steps.append({"tool": "delete", "args": {"target": m.group(1).strip()}})
        return steps

    def run(self, goal: str, state: State | None = None) -> State:
        state = state or State(goal=goal)
        self._state = state
        if not state.plan:
            state.plan = self.plan(goal)
        state.status = "running"
        outputs = []
        while state.step < len(state.plan):
            action = state.plan[state.step]
            fn, risky = self.tools[action["tool"]]
            if risky:
                state.status = "awaiting_approval"
                state.trace.append({"event": "approval_requested", "action": action})
                if not self.approve(action):
                    state.status = "rejected"
                    state.trace.append({"event": "approval_denied", "action": action})
                    state.result = "; ".join(outputs)
                    return state
                state.trace.append({"event": "approval_granted", "action": action})
                state.status = "running"
            try:
                out = fn(action["args"])
            except Exception as exc:  # tool failure is recorded, not hidden
                state.status = "failed"
                state.trace.append({"event": "tool_error", "action": action, "error": str(exc)})
                state.result = "; ".join(outputs)
                return state
            state.trace.append({"event": "tool_ok", "action": action, "output": out})
            outputs.append(out)
            state.step += 1
        state.status = "done"
        state.result = "; ".join(outputs) if outputs else "no applicable tool"
        return state

    @staticmethod
    def save(state: State, path: str | Path) -> None:
        Path(path).write_text(json.dumps(asdict(state), indent=2))

    @staticmethod
    def load(path: str | Path) -> State:
        return State(**json.loads(Path(path).read_text()))

def demo() -> None:
    orch = Orchestrator(approve=lambda a: True)
    s = orch.run("calculate 12*8 and lookup replica")
    print(s.status, "|", s.result)
    denied = Orchestrator().run("delete old-report")
    print(denied.status, "| risky action blocked without approval")

if __name__ == "__main__":
    demo()
