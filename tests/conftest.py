"""Offline test harness stubs for continual-learning-bench package imports."""
from __future__ import annotations

import importlib
import sys
import types
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parent.parent


class Query(BaseModel):
    prompt: str
    response_schema: Any = None
    instance_id: Optional[str] = None
    instance_index: Optional[int] = None


class Observation(BaseModel):
    content: str = ""
    instance_complete: bool = False


class Response(BaseModel):
    action: Any
    metadata: dict[str, Any] = {}


class UsageEvent(BaseModel):
    call_type: str = "completion"
    model: str = ""
    provider: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


class ContinualLearningSystem:
    def record_usage_event(self, event: Any) -> None:
        pass


class TokenBudgetTracker:
    def reset(self) -> None:
        pass

    def note_usage(self, **kwargs: Any) -> None:
        pass


def observation_marks_instance_complete(obs: Observation) -> bool:
    return bool(obs.instance_complete)


def register_system(name: str):
    def _dec(cls):
        return cls

    return _dec


def completion_with_structured_output(*args: Any, **kwargs: Any):
    raise RuntimeError("completion_with_structured_output must be mocked in offline tests")


def install_harness_stubs() -> str:
    """Register synthetic continual-learning-bench parent packages pointing to ./systems."""
    root_pkg = "clbench_harness"
    if root_pkg in sys.modules:
        return root_pkg

    root_mod = types.ModuleType(root_pkg)
    root_mod.__path__ = [str(REPO_ROOT)]
    sys.modules[root_pkg] = root_mod

    iface_mod = types.ModuleType(f"{root_pkg}.interface")
    iface_mod.ContinualLearningSystem = ContinualLearningSystem
    iface_mod.Observation = Observation
    iface_mod.Query = Query
    iface_mod.Response = Response
    iface_mod.observation_marks_instance_complete = observation_marks_instance_complete
    sys.modules[f"{root_pkg}.interface"] = iface_mod

    reg_mod = types.ModuleType(f"{root_pkg}.registry")
    reg_mod.register_system = register_system
    sys.modules[f"{root_pkg}.registry"] = reg_mod

    usage_mod = types.ModuleType(f"{root_pkg}.usage")
    usage_mod.UsageEvent = UsageEvent
    sys.modules[f"{root_pkg}.usage"] = usage_mod

    systems_pkg = types.ModuleType(f"{root_pkg}.systems")
    systems_pkg.__path__ = [str(REPO_ROOT / "systems")]
    sys.modules[f"{root_pkg}.systems"] = systems_pkg

    utils_mod = types.ModuleType(f"{root_pkg}.systems.utils")
    utils_mod.TokenBudgetTracker = TokenBudgetTracker
    utils_mod.completion_with_structured_output = completion_with_structured_output
    sys.modules[f"{root_pkg}.systems.utils"] = utils_mod

    return root_pkg


def import_system_module(name: str):
    root_pkg = install_harness_stubs()
    return importlib.import_module(f"{root_pkg}.systems.{name}.system")
