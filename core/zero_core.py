"""ZERO request analysis, task planning, risk cues, and optional persistence."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from starlite_agent import MAX_INPUT_CHARS, StarliteAgent


_TOKEN_PATTERN = re.compile(r"[^\W_]+", re.UNICODE)
_DATE_PATTERN = re.compile(r"\b(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})\b")
_NUMBER_PATTERN = re.compile(r"\b\d+(?:[.,]\d+)?\b")
_TASK_CUES = {
    "code": ("code", "bug", "error", "function", "test", "script", "program", "repository"),
    "plan": ("plan", "steps", "roadmap", "organize", "prioritize", "how do i"),
    "summary": ("summarize", "summary", "key points", "in brief"),
    "research": ("research", "compare", "latest", "sources", "evidence"),
    "decision": ("should i", "which is better", "help me choose", "pros and cons"),
}
_RISK_CUES = {
    "medical": ("diagnosis", "diagnose", "symptom", "medication", "treatment", "medical"),
    "legal": ("legal advice", "lawsuit", "court", "lawyer", "contract"),
    "financial": ("investment", "investing", "stock", "tax advice", "loan", "financial advice"),
}
_PLANS = {
    "code": [
        "Identify the requested behavior and relevant project context.",
        "Make the smallest change that addresses the underlying cause.",
        "Run focused tests or checks and report any remaining uncertainty.",
    ],
    "plan": [
        "Restate the desired outcome and constraints.",
        "Break the work into ordered, actionable steps.",
        "Add a way to verify completion and call out dependencies.",
    ],
    "summary": [
        "Extract the main claims and supporting details.",
        "Separate verified information from assumptions or gaps.",
        "Present the result at the requested level of detail.",
    ],
    "research": [
        "Identify the questions that need evidence.",
        "Use only sources or tools actually available in this session.",
        "Distinguish verified facts from model knowledge and unknowns.",
    ],
    "decision": [
        "Identify the decision criteria and constraints.",
        "Compare viable options against those criteria.",
        "Recommend an option with trade-offs and uncertainty.",
    ],
    "question": [
        "Determine what the user is asking.",
        "Answer directly using available context.",
        "State relevant assumptions and uncertainty.",
    ],
}


class AncestralPerception:
    """Extract simple, inspectable cues without fabricating embeddings."""

    def __init__(self, embed_dim: int = 256) -> None:
        if isinstance(embed_dim, bool) or not isinstance(embed_dim, int) or embed_dim < 1:
            raise ValueError("embed_dim must be a positive integer")
        self.embed_dim = embed_dim

    def ingest_text(self, text: str) -> dict[str, Any]:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")
        if len(text) > MAX_INPUT_CHARS:
            raise ValueError(f"text must be no longer than {MAX_INPUT_CHARS} characters")
        lowered = text.casefold()
        task_type = next(
            (kind for kind, cues in _TASK_CUES.items() if any(cue in lowered for cue in cues)),
            "question",
        )
        return {
            "text": text,
            "task_type": task_type,
            "entities": {
                "dates": _DATE_PATTERN.findall(text)[:20],
                "numbers": _NUMBER_PATTERN.findall(text)[:40],
            },
            "embedding": None,
        }


class GenerationalMemory:
    """Small explicit fact store; it does not infer or share personal facts."""

    def __init__(self) -> None:
        self.relations: list[dict[str, Any]] = []

    def add_relation(
        self,
        subject: str,
        predicate: str,
        obj: str,
        attrs: dict[str, Any] | None = None,
    ) -> None:
        if any(not isinstance(value, str) or not value.strip() for value in (subject, predicate, obj)):
            raise ValueError("subject, predicate, and object must be non-empty strings")
        if attrs is not None and not isinstance(attrs, dict):
            raise ValueError("attrs must be a JSON-compatible object")
        relation = {
            "subject": subject.strip(),
            "predicate": predicate.strip(),
            "object": obj.strip(),
            "attrs": attrs or {},
        }
        self.relations.append(relation)
        self.relations = self.relations[-2_000:]

    def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")
        terms = set(_TOKEN_PATTERN.findall(query.casefold()))
        ranked: list[tuple[int, int, dict[str, Any]]] = []
        for index, relation in enumerate(self.relations):
            text = " ".join((relation["subject"], relation["predicate"], relation["object"]))
            score = len(terms & set(_TOKEN_PATTERN.findall(text.casefold())))
            if score:
                ranked.append((score, index, relation))
        ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [dict(relation) for _, _, relation in ranked[:limit]]

    def serialize(self) -> dict[str, list[dict[str, Any]]]:
        return {"relations": [dict(relation) for relation in self.relations]}

    def deserialize(self, value: str | dict[str, Any]) -> None:
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError("memory state is not valid JSON") from exc
        if not isinstance(value, dict) or not isinstance(value.get("relations", []), list):
            raise ValueError("memory state must contain a relations list")
        relations = GenerationalMemory()
        for relation in value.get("relations", []):
            if not isinstance(relation, dict):
                raise ValueError("each relation must be an object")
            relations.add_relation(
                relation.get("subject"),
                relation.get("predicate"),
                relation.get("object"),
                relation.get("attrs", {}),
            )
        self.relations = relations.relations


class HybridReasoner:
    """Build a transparent request summary from extracted cues and explicit memory."""

    def reason(
        self,
        input_text: str,
        memory: GenerationalMemory,
        perception: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "task_type": perception["task_type"],
            "memory_matches": memory.search(input_text) if memory.relations else [],
            "basis": [
                f"classified request as {perception['task_type']}",
                "used explicit stored relations only",
                "left answer generation to the configured language model",
            ],
        }


class GoalPlanner:
    """Produce task-specific checklists rather than a fixed three-node placeholder."""

    def __init__(self) -> None:
        self.nodes: list[str] = []

    def decompose_goal(self, goal: str, task_type: str = "question") -> GoalPlanner:
        if not isinstance(goal, str) or not goal.strip():
            raise ValueError("goal must be a non-empty string")
        if task_type not in _PLANS:
            raise ValueError(f"unknown task type: {task_type}")
        self.nodes = list(_PLANS[task_type])
        return self


class EvolutionaryLearner:
    """Record explicit feedback metrics; this does not train or modify model weights."""

    def __init__(self, reasoner: HybridReasoner | None = None) -> None:
        self.reasoner = reasoner
        self.feedback: list[float] = []
        self.last_evaluation: float | None = None

    def learn_from_interaction(self, data: dict[str, Any]) -> None:
        if not isinstance(data, dict):
            raise ValueError("feedback data must be an object")
        score = data.get("feedback")
        if score is None:
            return
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1:
            raise ValueError("feedback must be a number between 0 and 1")
        self.feedback.append(float(score))
        self.feedback = self.feedback[-500:]

    def evaluate(self, tasks: list[Any], truths: list[float]) -> float:
        if not isinstance(tasks, list) or not isinstance(truths, list) or len(tasks) != len(truths):
            raise ValueError("tasks and truths must be lists of equal length")
        if not truths:
            raise ValueError("at least one truth value is required")
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1
            for value in truths
        ):
            raise ValueError("truth values must be numbers between 0 and 1")
        self.last_evaluation = sum(truths) / len(truths)
        return self.last_evaluation

    def evolve(self, fitness: float) -> None:
        if isinstance(fitness, bool) or not isinstance(fitness, (int, float)) or not 0 <= fitness <= 1:
            raise ValueError("fitness must be a number between 0 and 1")
        self.last_evaluation = float(fitness)


class EthicalFilter:
    """Flag high-stakes topics for caution; flags are not a safety guarantee."""

    def review(self, content: str) -> dict[str, Any]:
        if not isinstance(content, str):
            raise ValueError("content must be text")
        lowered = content.casefold()
        flags = [
            category
            for category, cues in _RISK_CUES.items()
            if any(cue in lowered for cue in cues)
        ]
        return {
            "risk_flags": flags,
            "requires_caution": bool(flags),
            "notice": "Heuristic topic flags are advisory, not proof of safety or correctness.",
        }


class ZeroAGI:
    """ZERO preflights a request, plans it, and delegates generation to the local model."""

    def __init__(
        self,
        state_dir: str | Path | None = None,
        embed_dim: int = 256,
        agent: StarliteAgent | None = None,
    ) -> None:
        self.perception = AncestralPerception(embed_dim=embed_dim)
        self.memory = GenerationalMemory()
        self.reasoner = HybridReasoner()
        self.planner = GoalPlanner()
        self.learner = EvolutionaryLearner(self.reasoner)
        self.ethics = EthicalFilter()
        self.agent = agent if agent is not None else StarliteAgent()
        self.cycle = 0
        self.state_file = Path(state_dir).expanduser() / "zero_state.json" if state_dir else None
        self.last_analysis: dict[str, Any] | None = None
        self.load_state()

    def analyze(self, input_text: str, goal: str | None = None) -> dict[str, Any]:
        perception = self.perception.ingest_text(input_text)
        reasoning = self.reasoner.reason(input_text, self.memory, perception)
        plan = self.planner.decompose_goal(goal or input_text, perception["task_type"])
        review = self.ethics.review(input_text)
        self.cycle += 1
        self.last_analysis = {
            "cycle": self.cycle,
            "task_type": perception["task_type"],
            "entities": perception["entities"],
            "reasoning": reasoning,
            "plan": list(plan.nodes),
            **review,
        }
        return self.last_analysis

    def process(self, input_text: str, goal: str | None = None) -> dict[str, Any]:
        analysis = self.analyze(input_text, goal)
        prompt = (
            "Answer the user using this request analysis as fallible guidance. "
            "Follow the plan when useful, correct it when it does not fit, and do not claim "
            "that the heuristic risk flags prove the answer safe or correct. For high-stakes "
            "topics, state limits and encourage appropriate qualified advice.\n"
            f"{json.dumps({'user_request': input_text, 'zero_analysis': analysis}, ensure_ascii=True)}"
        )
        answer = self.agent.chat(prompt)
        self.save_state()
        return {
            **analysis,
            "input": input_text,
            "output": answer,
            "state_file_path": str(self.state_file) if self.state_file else None,
        }

    def learn_from_interaction(self, feedback: float | None = None) -> None:
        self.learner.learn_from_interaction({"feedback": feedback})
        self.save_state()

    def get_status(self) -> dict[str, Any]:
        return {
            "requests_analyzed": self.cycle,
            "stored_relations": len(self.memory.relations),
            "feedback_samples": len(self.learner.feedback),
            "last_feedback_average": (
                sum(self.learner.feedback) / len(self.learner.feedback)
                if self.learner.feedback
                else None
            ),
            "persistent_state": str(self.state_file) if self.state_file else None,
        }

    def save_state(self) -> None:
        if self.state_file is None:
            return
        state = {
            "cycle": self.cycle,
            "memory": self.memory.serialize(),
            "feedback": self.learner.feedback,
            "last_evaluation": self.learner.last_evaluation,
        }
        contents = json.dumps(state, indent=2, ensure_ascii=True) + "\n"
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            file_descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{self.state_file.name}.",
                suffix=".tmp",
                dir=self.state_file.parent,
            )
            temporary_path = Path(temporary_name)
            with os.fdopen(file_descriptor, "w", encoding="utf-8") as file:
                file.write(contents)
                file.flush()
                os.fsync(file.fileno())
            temporary_path.replace(self.state_file)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

    def load_state(self) -> None:
        if self.state_file is None or not self.state_file.exists():
            return
        try:
            state = json.loads(self.state_file.read_text(encoding="utf-8"))
            if not isinstance(state, dict):
                raise ValueError("state must be an object")
            cycle = state.get("cycle", 0)
            if isinstance(cycle, bool) or not isinstance(cycle, int) or cycle < 0:
                raise ValueError("cycle must be a non-negative integer")
            feedback = state.get("feedback", [])
            if not isinstance(feedback, list):
                raise ValueError("feedback must be a list")
            learner = EvolutionaryLearner(self.reasoner)
            for score in feedback:
                learner.learn_from_interaction({"feedback": score})
            last_evaluation = state.get("last_evaluation")
            if last_evaluation is not None:
                learner.evolve(last_evaluation)
            self.memory.deserialize(state.get("memory", {"relations": []}))
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise RuntimeError(f"cannot load ZERO state at {self.state_file}: {exc}") from exc
        self.cycle = cycle
        self.learner = learner
