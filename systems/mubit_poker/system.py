"""Experimental session-stateful ICL hybrid for exploitable poker.

IMPORTANT — ISOLATED EXPERIMENTAL HYBRID (NOT PURE CROSS-INSTANCE MEMORY):
This variant subclasses ``MubitGenAISystem`` (using the native ``google-genai``
SDK) and combines two distinct mechanisms across poker hands:

1. **Rolling multi-hand ICL session window (``MAX_SESSION_MESSAGES = 120``):**
   Unlike ``mubit`` and ``mubit_tuned`` — which reset ``self.messages = []`` at
   every hand boundary — ``mubit_poker`` retains up to 120 raw conversation
   messages across hand boundaries so the model adapts play via in-context
   history.
2. **Opt-in Mubit Learnings:** Distilled per-opponent lessons stored and
   retrieved across hands via Mubit's ``remember()`` / ``recall()`` (or disabled
   when ``learnings_enabled=False`` for Pure Proxy mode).

Because retaining raw multi-hand conversation context conflates multi-turn ICL
with cross-instance memory, ``mubit_poker`` is **excluded** from pure
cross-instance Mubit memory comparisons. Use ``mubit`` or ``mubit_tuned`` for
memory-only evaluation with strict hand-boundary resets.
"""

from __future__ import annotations


from ...registry import register_system
from ..mubit_genai.system import MubitGenAISystem
from ...interface import Observation, Query, observation_marks_instance_complete


@register_system("mubit_poker")
class MubitPokerSystem(MubitGenAISystem):
    """Experimental hybrid: google-genai 120-message rolling ICL window + Mubit Learnings."""

    MAX_SESSION_MESSAGES = 120

    def observe(
        self, observation: Observation, next_query: Query = None
    ) -> None:
        instance_complete = observation_marks_instance_complete(observation)
        content = observation.content.strip()

        self._last_turn_feedback = content or None

        # Capture episode + write lesson when opt-in Learnings are enabled.
        if self._last_response is not None:
            _a = self._last_response.action
            _astr = _a.model_dump_json() if hasattr(_a, "model_dump_json") else str(_a)
            self._episode_steps.append((_astr, content))

        if (
            self.learnings_enabled
            and instance_complete
            and self._last_query
            and self._last_response
        ):
            self._write_lesson(self._last_query, self._last_response, content)

        if content:
            self._add_message("user", f"FEEDBACK: {content}")

        if instance_complete:
            # Experimental hybrid difference: do NOT clear conversation history
            # at hand boundaries — retain a rolling window up to
            # MAX_SESSION_MESSAGES so play adapts across hands via ICL, while
            # Mubit Learnings (when enabled) still inject at hand boundaries.
            if len(self.messages) > self.MAX_SESSION_MESSAGES:
                self.messages = self.messages[-self.MAX_SESSION_MESSAGES:]
            self._last_turn_feedback = None
            self._at_instance_boundary = True
            self._episode_steps = []
            self._instance_first_prompt = None

    @property
    def name(self) -> str:
        return "mubit_poker"
