"""Tests of the reasoning (thinking) display (spec 16.7, 16.8).

`reasoning.py` uses only the standard library and is loaded straight from the file.
The wiring in `middleware.py` is checked on its source text.
"""

import importlib.util
import pathlib

import pytest

BACKEND = pathlib.Path(__file__).resolve().parents[2] / "backend" / "open_webui"
_spec = importlib.util.spec_from_file_location(
    "rocket_reasoning", BACKEND / "utils" / "reasoning.py"
)
rz = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rz)


def test_extract_prefers_reasoning_content_and_accepts_reasoning():
    assert rz.extract_reasoning({"reasoning_content": "a", "reasoning": "b"}) == "a"
    assert rz.extract_reasoning({"reasoning": "b"}) == "b"


@pytest.mark.parametrize(
    "part",
    [None, "x", {}, {"reasoning_content": None}, {"reasoning_content": "  \n"}, {"reasoning_content": 3}],
)
def test_extract_returns_empty_without_reasoning(part):
    assert rz.extract_reasoning(part) == ""


@pytest.mark.parametrize("text", ["", "  ", "\n\n", None])
def test_blank_reasoning_produces_no_block(text):
    assert rz.reasoning_details(text) == ""
    assert rz.reasoning_details(text, 3) == ""


def test_block_states():
    open_block = rz.reasoning_details("passo 1\npasso 2")
    assert 'type="reasoning" done="false"' in open_block
    assert "> passo 1\n> passo 2" in open_block
    done = rz.reasoning_details("x", 4)
    assert 'done="true" duration="4"' in done


def test_compose_puts_reasoning_before_answer_without_mixing():
    out = rz.compose_message_content({"content": "resposta", "reasoning_content": "pensei"})
    assert out.index("pensei") < out.index("resposta")
    assert out.endswith("</details>\n\nresposta")
    assert "pensei" not in out.split("</details>")[1]


def test_compose_without_reasoning_is_unchanged():
    assert rz.compose_message_content({"content": "resposta"}) == "resposta"
    assert rz.compose_message_content({"content": "resposta", "reasoning_content": ""}) == "resposta"
    assert "<details" not in rz.compose_message_content({"content": "oi", "reasoning": " "})


def test_compose_reasoning_only():
    out = rz.compose_message_content({"content": "", "reasoning_content": "so pensei"})
    assert out.startswith("<details") and out.endswith("</details>")


def test_close_reasoning_block_sets_duration_once():
    block = {"type": "reasoning", "started_at": 10.0}
    rz.close_reasoning_block(block, 15.9)
    assert block["duration"] == 5
    rz.close_reasoning_block(block, 99.0)
    assert block["duration"] == 5
    text = {"type": "text"}
    rz.close_reasoning_block(text, 1.0)
    assert "duration" not in text


def test_middleware_is_wired_to_the_helpers():
    src = (BACKEND / "utils" / "middleware.py").read_text(encoding="utf-8")
    assert "from open_webui.utils.reasoning import" in src
    assert "extract_reasoning(delta)" in src
    assert "compose_message_content(first_message)" in src
    assert "close_reasoning_block(" in src
    assert 'reasoning_details(block["content"], reasoning_duration)' in src
