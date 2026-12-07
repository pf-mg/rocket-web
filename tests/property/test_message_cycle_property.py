"""Property 9: a message history with a cycle terminates (bug condition exploration).

Bug 1.11 (GHSA-jqhh): ``get_message_list`` follows ``parentId`` links with no
visited set, so a history with a cycle (or a self-loop) loops forever while the
list grows.

The function is extracted from ``backend/open_webui/utils/misc.py`` by AST and
run in a child Python process, so an infinite loop is killed by a timeout and
never hangs the pytest run (a stuck thread cannot be killed).

Reference model (written here): walk from the start id through ``parentId``,
stop at a missing/empty parent or at the first id already seen, and return the
visited messages in root-to-start order, without repeated ids.

The cyclic property fails today and carries ``xfail(strict=True)``. The
acyclic property passes today and is kept as a guard.

**Validates: Requirements 2.11**
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import Phase, HealthCheck, given, settings, strategies as st

MISC = Path(__file__).resolve().parents[2] / "backend" / "open_webui" / "utils" / "misc.py"
TIME_LIMIT = 3
NO_SHRINK = (Phase.explicit, Phase.reuse, Phase.generate)


def _function_source(name: str) -> str:
    src = MISC.read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(src, node)
    raise AssertionError(f"{name} not found in {MISC}")


RUNNER = _function_source("get_message_list") + """
import json, sys
data = json.load(sys.stdin)
res = get_message_list(data["messages"], data["start"])
print(json.dumps(None if res is None else [m["id"] for m in res]))
"""


def run_get_message_list(messages: dict, start: str):
    """Return ('ok', ids) or ('timeout', None)."""
    try:
        proc = subprocess.run(
            [sys.executable, "-c", RUNNER],
            input=json.dumps({"messages": messages, "start": start}),
            capture_output=True,
            text=True,
            timeout=TIME_LIMIT,
        )
    except subprocess.TimeoutExpired:
        return "timeout", None
    assert proc.returncode == 0, proc.stderr
    return "ok", json.loads(proc.stdout)


def reference(messages: dict, start: str):
    if start not in messages:
        return None
    seen, path, cur = set(), [], start
    while cur and cur in messages and cur not in seen:
        seen.add(cur)
        path.append(cur)
        cur = messages[cur]["parentId"]
    return list(reversed(path))


@st.composite
def histories(draw, cyclic: bool):
    n = draw(st.integers(min_value=1, max_value=8))
    ids = [f"m{i}" for i in range(n)]
    messages = {}
    for i, mid in enumerate(ids):
        if cyclic:
            parent = draw(st.sampled_from([None] + ids))  # may be self or a back edge
        else:
            parent = draw(st.sampled_from([None] + ids[:i]))
        messages[mid] = {"id": mid, "parentId": parent, "role": "user", "content": mid}
    if cyclic:
        # force at least one cycle reachable from the start
        a = draw(st.sampled_from(ids))
        b = draw(st.sampled_from(ids))
        messages[a]["parentId"] = b
        # walk b -> ... -> a so that the cycle closes (self-loop when a == b)
        if a != b:
            messages[b]["parentId"] = a
    start = draw(st.sampled_from(ids + ["missing"]))
    return messages, start


def has_cycle_from(messages: dict, start: str) -> bool:
    seen, cur = set(), start
    while cur and cur in messages:
        if cur in seen:
            return True
        seen.add(cur)
        cur = messages[cur]["parentId"]
    return False


SETTINGS = settings(
    max_examples=100,
    deadline=None,
    phases=NO_SHRINK,
    suppress_health_check=list(HealthCheck),
)


@SETTINGS
@given(histories(cyclic=False))
def test_acyclic_history_returns_root_to_start_path(case):
    messages, start = case
    status, ids = run_get_message_list(messages, start)
    assert status == "ok"
    assert ids == reference(messages, start)


@pytest.mark.xfail(strict=True, reason="bug 1.11 (GHSA-jqhh): fixed by task 12.1")
@SETTINGS
@given(histories(cyclic=True))
def test_cyclic_history_terminates_without_repeated_ids(case):
    messages, start = case
    status, ids = run_get_message_list(messages, start)
    assert status == "ok", f"get_message_list did not terminate within {TIME_LIMIT}s"
    if ids is not None:
        assert len(ids) == len(set(ids))
    assert ids == reference(messages, start)
