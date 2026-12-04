"""Functional unit tests for scripts/analyze_results.py and systems/* integrations."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

from pydantic import BaseModel

from tests.conftest import Observation, Query, UsageEvent, import_system_module

REPO_ROOT = Path(__file__).resolve().parent.parent


class DummyAction(BaseModel):
    action: str = "CALL"


class FakeMubitClient:
    def __init__(self) -> None:
        self.run_ids: list[str] = []
        self.recall_calls: list[dict] = []
        self.remember_calls: list[dict] = []
        self.outcome_calls: list[dict] = []
        self.reflect_calls: list[dict] = []
        self.lessons: list[dict] = [
            {"id": "entry-1", "text": "Opponent Alice folds to 3-bets.", "metadata": {}}
        ]

    def set_run_id(self, run_id: str) -> None:
        self.run_ids.append(run_id)

    def recall(self, **kwargs):
        self.recall_calls.append(kwargs)
        return {"evidence": self.lessons}

    def remember(self, **kwargs):
        self.remember_calls.append(kwargs)
        return {"ok": True}

    def record_outcome(self, **kwargs):
        self.outcome_calls.append(kwargs)
        return {"ok": True}

    def reflect(self, **kwargs):
        self.reflect_calls.append(kwargs)
        return {"ok": True}


def test_analyze_results_runs_cleanly_and_has_no_bsm_solver(capsys) -> None:
    spec = importlib.util.spec_from_file_location(
        "analyze_results", REPO_ROOT / "scripts" / "analyze_results.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    mod.main()
    out = capsys.readouterr().out
    assert "mubit_bsm" not in out
    assert "mubit-bsm-3.5flash" in out
    assert "mubit_genai" in out
    assert "11.6%" in out
    assert "mubit-db-3" in out
    assert "mubit-quick-3" in out


def test_mubit_helpers_and_default_endpoint() -> None:
    mod = import_system_module("mubit")

    assert mod.DEFAULT_ENDPOINT == "https://api.mubit.ai"
    assert mod._parse_outcome("Hand 3 complete: You WON! (+4.0)") == "won"
    assert mod._parse_outcome("Hand 4 complete: You LOST! (-2.0)") == "lost"
    assert mod._parse_outcome("Hand 5 complete: You TIED!") == "tied"
    assert mod._parse_outcome("Turn feedback only") is None

    poker_prompt = "Game state\nOpponent: AggroBot\nChoose FOLD, CALL, or RAISE."
    assert mod._extract_opponent(poker_prompt) == "AggroBot"
    assert mod._detect_task(poker_prompt) == "poker"
    assert mod._detect_task("--- Scan 1/90 ---\nDetected peaks:\nfreq: 24.0 MHz") == "bsm"
    assert mod._detect_task("Resolve each repository issue below") == "codebase"
    assert mod._detect_task("Run SQL exploratory queries on sqlite") == "database"
    assert mod._detect_task("Predict annual sales") == "generic"

    poker_key = mod._build_retrieval_key(poker_prompt, None)
    assert "AggroBot" in poker_key

    bsm_key = mod._build_retrieval_key(
        "--- Scan 4/90 ---\nDetected peaks:\nfreq: 31.5 MHz, power: -12 dBm, width: 15 MHz",
        None,
    )
    assert "31.5" in bsm_key

    lesson = mod._distill_poker_lesson(
        poker_prompt,
        json.dumps({"action": "RAISE"}),
        "Hand 1 complete: You WON!\nNet chip change: +3.0",
    )
    assert "Opponent AggroBot" in lesson
    assert "RAISE" in lesson
    assert "won" in lesson

    cb_lesson = mod._distill_codebase_lesson(
        "Repository: org/repo\nValueError: bad input",
        '{"command": "pytest tests/test_a.py"}',
        "SOLVED",
        episode=[("sed -i 's/a/b/' src/app.py", "1 passed")],
    )
    assert "[org/repo]" in cb_lesson
    assert "SOLVED" in cb_lesson

    bsm_lesson = mod._distill_bsm_lesson(
        "--- Scan 2/90 ---\nDetected peaks:\nfreq: 31.5 MHz, power: -10 dBm, width: 15 MHz",
        json.dumps({"transmitters": [{"center_freq": 31.5, "bandwidth": 15.0}]}),
        "ok",
    )
    assert "Scan 2" in bsm_lesson
    assert "31.5MHz" in bsm_lesson

    generic = mod._distill_generic_lesson("prompt", "act", "fb")
    assert "fb" in generic and "act" in generic


def test_pure_proxy_vs_learnings_toggle_mubit(monkeypatch) -> None:
    mod = import_system_module("mubit")

    monkeypatch.delenv("MUBIT_API_KEY", raising=False)
    monkeypatch.delenv("MUBIT_LEARNINGS", raising=False)

    def fake_completion(**kwargs):
        return DummyAction(action="RAISE"), UsageEvent(input_tokens=10, output_tokens=5, total_tokens=15)

    monkeypatch.setattr(mod, "completion_with_structured_output", fake_completion)

    # 1) Pure Proxy via explicit learnings_enabled=False
    sys_proxy = mod.MubitMemorySystem(learnings_enabled=False)
    client_proxy = FakeMubitClient()
    sys_proxy._client = client_proxy

    q1 = Query(prompt="Opponent: Alice\nChoose FOLD, CALL, or RAISE.", response_schema=DummyAction, instance_id="h1")
    resp_proxy = sys_proxy.respond(q1)
    assert resp_proxy.metadata["mode"] == "pure_proxy"
    assert resp_proxy.metadata["learnings_enabled"] is False
    assert resp_proxy.metadata["retrieved_count"] == 0
    assert sys_proxy.messages[0]["content"] == q1.prompt  # zero prompt mutation
    assert client_proxy.recall_calls == []

    sys_proxy.observe(Observation(content="Hand 1 complete: You WON!", instance_complete=True))
    assert client_proxy.remember_calls == []
    assert sys_proxy.messages == []

    # 2) Pure Proxy via MUBIT_LEARNINGS=off env var
    monkeypatch.setenv("MUBIT_LEARNINGS", "off")
    sys_env_proxy = mod.MubitMemorySystem()
    assert sys_env_proxy.learnings_enabled is False
    monkeypatch.delenv("MUBIT_LEARNINGS", raising=False)

    # 3) Opt-in Learnings (learnings_enabled=True)
    sys_learn = mod.MubitMemorySystem(learnings_enabled=True)
    client_learn = FakeMubitClient()
    sys_learn._client = client_learn

    resp_learn = sys_learn.respond(q1)
    assert resp_learn.metadata["mode"] == "learnings"
    assert resp_learn.metadata["learnings_enabled"] is True
    assert resp_learn.metadata["retrieved_count"] == 1
    assert mod.MEMORY_BLOCK_HEADER in sys_learn.messages[0]["content"]
    assert len(client_learn.recall_calls) == 1

    sys_learn.observe(Observation(content="Hand 1 complete: You WON!", instance_complete=True))
    assert len(client_learn.remember_calls) == 1
    assert client_learn.remember_calls[0]["upsert_key"] == "lesson:Alice:won"
    assert sys_learn.messages == []


def test_pure_proxy_vs_learnings_toggle_genai(monkeypatch) -> None:
    genai_mod = import_system_module("mubit_genai")

    def fake_genai(self, system_content, contents, response_schema):
        return DummyAction(action="CALL"), UsageEvent(input_tokens=12, output_tokens=4, total_tokens=16)

    monkeypatch.setattr(genai_mod.MubitGenAISystem, "_genai_completion", fake_genai)

    sys_proxy = genai_mod.MubitGenAISystem(learnings_enabled=False)
    client = FakeMubitClient()
    sys_proxy._client = client

    q = Query(prompt="Predict sales", response_schema=DummyAction, instance_id="s1")
    r_proxy = sys_proxy.respond(q)
    assert r_proxy.metadata["mode"] == "pure_proxy"
    assert r_proxy.metadata["retrieved_count"] == 0
    assert sys_proxy.messages[0]["content"] == q.prompt
    assert client.recall_calls == []

    sys_learn = genai_mod.MubitGenAISystem(learnings_enabled=True)
    sys_learn._client = client
    r_learn = sys_learn.respond(q)
    assert r_learn.metadata["mode"] == "learnings"
    assert r_learn.metadata["retrieved_count"] == 1
    assert len(client.recall_calls) == 1


def test_instance_boundary_clearing_vs_mubit_poker(monkeypatch) -> None:
    mubit_mod = import_system_module("mubit")
    tuned_mod = import_system_module("mubit_tuned")
    poker_mod = import_system_module("mubit_poker")
    genai_mod = import_system_module("mubit_genai")

    monkeypatch.setattr(
        mubit_mod,
        "completion_with_structured_output",
        lambda **kw: (DummyAction(action="CALL"), None),
    )
    monkeypatch.setattr(
        genai_mod.MubitGenAISystem,
        "_genai_completion",
        lambda self, sc, c, rs: (DummyAction(action="CALL"), None),
    )

    q = Query(prompt="Opponent: Bob\nChoose FOLD, CALL, or RAISE.", response_schema=DummyAction, instance_id="h1")

    for cls in (mubit_mod.MubitMemorySystem, tuned_mod.MubitTunedSystem):
        sys_inst = cls(learnings_enabled=False)
        sys_inst.respond(q)
        assert len(sys_inst.messages) == 2
        sys_inst.observe(Observation(content="Hand 1 complete: You WON!", instance_complete=True))
        assert sys_inst.messages == []

    poker_sys = poker_mod.MubitPokerSystem(learnings_enabled=False)
    assert poker_sys.MAX_SESSION_MESSAGES == 120
    # Seed > 120 messages and verify hand completion retains bounded rolling window
    poker_sys.messages = [{"role": "user", "content": f"m{i}"} for i in range(130)]
    poker_sys._last_query = q
    poker_sys._last_response = SimpleNamespace(action=DummyAction(action="CALL"))
    poker_sys.observe(Observation(content="Hand 1 complete: You WON!", instance_complete=True))
    assert len(poker_sys.messages) == 120
    assert poker_sys.messages[-1]["content"] == "FEEDBACK: Hand 1 complete: You WON!"


def test_mubit_full_outcome_signal_and_reflect(monkeypatch) -> None:
    mubit_mod = import_system_module("mubit")
    full_mod = import_system_module("mubit_full")

    monkeypatch.setattr(
        mubit_mod,
        "completion_with_structured_output",
        lambda **kw: (DummyAction(action="RAISE"), None),
    )

    sys_full = full_mod.MubitFullSystem(reflect_every=2, learnings_enabled=True)
    client = FakeMubitClient()
    sys_full._client = client

    # Lost hand must send negative signal (< 0) and outcome="failure"
    q1 = Query(prompt="Opponent: Alice\nFOLD CALL RAISE", response_schema=DummyAction, instance_id="h1")
    sys_full.respond(q1)
    sys_full.observe(Observation(content="Hand 1 complete: You LOST!", instance_complete=True))

    # Won hand must send positive signal (> 0) and outcome="success"
    q2 = Query(prompt="Opponent: Alice\nFOLD CALL RAISE", response_schema=DummyAction, instance_id="h2")
    sys_full.respond(q2)
    sys_full.observe(Observation(content="Hand 2 complete: You WON!", instance_complete=True))

    # Non-outcome feedback containing "WON" as a substring must stay neutral
    q3 = Query(prompt="Opponent: Alice\nFOLD CALL RAISE", response_schema=DummyAction, instance_id="h3")
    sys_full.respond(q3)
    sys_full.observe(Observation(content="That was a WONDERFUL move!", instance_complete=True))

    assert len(client.outcome_calls) == 3
    lost_call, won_call, wonderful_call = client.outcome_calls
    assert lost_call["outcome"] == "failure"
    assert lost_call["signal"] < 0
    assert won_call["outcome"] == "success"
    assert won_call["signal"] > 0
    assert wonderful_call["outcome"] == "neutral"
    assert wonderful_call["signal"] == 0.0
    assert len(client.reflect_calls) == 1


def test_default_pure_proxy_across_all_five_systems(monkeypatch) -> None:
    mubit_mod = import_system_module("mubit")
    genai_mod = import_system_module("mubit_genai")
    tuned_mod = import_system_module("mubit_tuned")
    full_mod = import_system_module("mubit_full")
    poker_mod = import_system_module("mubit_poker")

    captured_litellm_messages: list[list[dict[str, str]]] = []
    captured_genai_system: list[str] = []

    def fake_completion(**kwargs):
        captured_litellm_messages.append(kwargs["messages"])
        return DummyAction(action="CALL"), UsageEvent(input_tokens=10, output_tokens=5, total_tokens=15)

    def fake_genai(self, system_content, contents, response_schema):
        captured_genai_system.append(system_content)
        return DummyAction(action="CALL"), UsageEvent(input_tokens=12, output_tokens=4, total_tokens=16)

    monkeypatch.setattr(mubit_mod, "completion_with_structured_output", fake_completion)
    monkeypatch.setattr(genai_mod.MubitGenAISystem, "_genai_completion", fake_genai)
    monkeypatch.delenv("MUBIT_API_KEY", raising=False)

    litellm_classes = (
        mubit_mod.MubitMemorySystem,
        tuned_mod.MubitTunedSystem,
        full_mod.MubitFullSystem,
    )
    genai_classes = (
        genai_mod.MubitGenAISystem,
        poker_mod.MubitPokerSystem,
    )

    q = Query(prompt="Opponent: Alice\nChoose FOLD, CALL, or RAISE.", response_schema=DummyAction, instance_id="h1")

    for env_val in (None, "", "invalid", "off"):
        if env_val is None:
            monkeypatch.delenv("MUBIT_LEARNINGS", raising=False)
        else:
            monkeypatch.setenv("MUBIT_LEARNINGS", env_val)

        for cls in litellm_classes + genai_classes:
            captured_litellm_messages.clear()
            captured_genai_system.clear()
            inst = cls()
            client = FakeMubitClient()
            inst._client = client

            assert inst.learnings_enabled is False, (cls.__name__, env_val)
            resp = inst.respond(q)
            assert resp.metadata["mode"] == "pure_proxy"
            assert resp.metadata["learnings_enabled"] is False
            assert resp.metadata["retrieved_count"] == 0
            assert inst.messages[0]["content"] == q.prompt

            inst.observe(Observation(content="Hand 1 complete: You WON!", instance_complete=True))
            assert client.recall_calls == []
            assert client.remember_calls == []
            assert client.outcome_calls == []
            assert client.reflect_calls == []

            if cls in litellm_classes:
                sent = captured_litellm_messages[-1]
                assert all(m["role"] != "system" for m in sent)
            else:
                assert captured_genai_system[-1] == ""

    # Custom user system_prompt passes through without RESPONSE_SYSTEM_PROMPT
    monkeypatch.delenv("MUBIT_LEARNINGS", raising=False)
    captured_litellm_messages.clear()
    sys_custom = mubit_mod.MubitMemorySystem(system_prompt="Custom prompt")
    sys_custom.respond(q)
    assert captured_litellm_messages[-1][0] == {"role": "system", "content": "Custom prompt"}
    assert mubit_mod.RESPONSE_SYSTEM_PROMPT not in captured_litellm_messages[-1][0]["content"]

    captured_genai_system.clear()
    genai_custom = genai_mod.MubitGenAISystem(system_prompt="Custom genai prompt")
    genai_custom.respond(q)
    assert captured_genai_system[-1] == "Custom genai prompt"
    assert mubit_mod.RESPONSE_SYSTEM_PROMPT not in captured_genai_system[-1]


def test_learnings_opt_in_injects_response_system_prompt(monkeypatch) -> None:
    mubit_mod = import_system_module("mubit")
    genai_mod = import_system_module("mubit_genai")

    captured_litellm_messages: list[list[dict[str, str]]] = []
    captured_genai_system: list[str] = []

    monkeypatch.setattr(
        mubit_mod,
        "completion_with_structured_output",
        lambda **kw: (captured_litellm_messages.append(kw["messages"]) or DummyAction(action="CALL"), None),
    )

    def fake_genai(self, system_content, contents, response_schema):
        captured_genai_system.append(system_content)
        return DummyAction(action="CALL"), None

    monkeypatch.setattr(genai_mod.MubitGenAISystem, "_genai_completion", fake_genai)

    for truthy in ("1", "true", "on", "yes"):
        monkeypatch.setenv("MUBIT_LEARNINGS", truthy)
        inst = mubit_mod.MubitMemorySystem()
        assert inst.learnings_enabled is True

    monkeypatch.delenv("MUBIT_LEARNINGS", raising=False)
    q = Query(prompt="Predict sales", response_schema=DummyAction, instance_id="s1")

    sys_mubit = mubit_mod.MubitMemorySystem(learnings_enabled=True)
    sys_mubit._client = FakeMubitClient()
    resp_mubit = sys_mubit.respond(q)
    assert resp_mubit.metadata["mode"] == "learnings"
    assert captured_litellm_messages[-1][0]["role"] == "system"
    assert mubit_mod.RESPONSE_SYSTEM_PROMPT in captured_litellm_messages[-1][0]["content"]

    sys_genai = genai_mod.MubitGenAISystem(learnings_enabled=True)
    sys_genai._client = FakeMubitClient()
    sys_genai.respond(q)
    assert mubit_mod.RESPONSE_SYSTEM_PROMPT in captured_genai_system[-1]


def test_mubit_genai_respects_instance_boundary_on_multiturn(monkeypatch) -> None:
    mubit_mod = import_system_module("mubit")
    genai_mod = import_system_module("mubit_genai")

    monkeypatch.setattr(
        genai_mod.MubitGenAISystem,
        "_genai_completion",
        lambda self, sc, c, rs: (DummyAction(action="CALL"), None),
    )

    sys_genai = genai_mod.MubitGenAISystem(learnings_enabled=True)
    client = FakeMubitClient()
    sys_genai._client = client

    q_turn1 = Query(
        prompt="Opponent: Alice\nChoose FOLD, CALL, or RAISE.",
        response_schema=DummyAction,
        instance_id="h1",
    )
    q_turn2 = Query(
        prompt="Opponent raised 2bb. Choose FOLD, CALL, or RAISE.",
        response_schema=DummyAction,
        instance_id="h1",
    )

    r1 = sys_genai.respond(q_turn1)
    assert len(client.recall_calls) == 1
    assert r1.metadata["retrieved_count"] == 1
    assert mubit_mod.MEMORY_BLOCK_HEADER in sys_genai.messages[0]["content"]
    assert sys_genai._instance_first_prompt == q_turn1.prompt

    sys_genai.observe(Observation(content="Turn 1 accepted", instance_complete=False))

    r2 = sys_genai.respond(q_turn2)
    assert len(client.recall_calls) == 1  # no second recall within same instance
    assert r2.metadata["retrieved_count"] == 0
    assert sys_genai.messages[-2]["content"] == q_turn2.prompt
    assert sys_genai._instance_first_prompt == q_turn1.prompt

    sys_genai.observe(Observation(content="Hand 1 complete: You WON!", instance_complete=True))
    assert sys_genai._at_instance_boundary is True
    assert sys_genai._instance_first_prompt is None
    assert len(client.remember_calls) == 1
    assert client.remember_calls[0]["upsert_key"] == "lesson:Alice:won"

    # New instance boundary recalls again
    q_next = Query(
        prompt="Opponent: Alice\nChoose FOLD, CALL, or RAISE.",
        response_schema=DummyAction,
        instance_id="h2",
    )
    r_next = sys_genai.respond(q_next)
    assert len(client.recall_calls) == 2
    assert r_next.metadata["retrieved_count"] == 1
