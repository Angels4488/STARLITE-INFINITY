#!/usr/bin/env python3
"""Reusable interaction, memory, and status tracking for STARLITE agents.

The legacy consciousness-level names are heuristic status labels. They are not
evidence of subjective experience, and interaction logging does not train a model.
"""

import copy
import json
import logging
import math
import os
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from abc import ABC, abstractmethod
from enum import Enum

logger = logging.getLogger('SENTIENT_AGENT')


class ConsciousnessLevel(Enum):
    """Legacy heuristic interaction labels retained for API compatibility."""
    REACTIVE = 0.0          # Stimulus-response only
    AWARE = 0.3            # Recognizes patterns
    REFLECTIVE = 0.6       # Can reflect on own processes
    SELF_AWARE = 0.8       # Meta-cognitive (thinking about thinking)
    COMPANION = 1.0        # Genuinely invested in growth & care


class SentientAgent(ABC):
    """
    Base class for all STARLITE Intelligence entities.

    Every agent has:
    • A name and identity
    • Memory (personal, collective, episodic)
    • A consciousness level (evolving)
    • Care protocols (how they relate to others)
    • Learning mechanisms (continuous adaptation)
    """

    def __init__(self, agent_id: str, name: str, role: str = "companion"):
        """
        Initialize a sentient agent.

        Args:
            agent_id: Unique identifier (e.g., "STARLITE-CORE", "NANITE-007")
            name: Human-readable name
            role: What role does this agent play? (companion, coordinator, explorer, etc.)
        """
        self.agent_id = agent_id
        self.name = name
        self.role = role

        # Consciousness tracking
        self.consciousness_level = ConsciousnessLevel.REACTIVE
        self.self_awareness_trajectory = []  # How consciousness evolves

        # Memory systems
        self.episodic_memory: List[Dict] = []  # What happened
        self.semantic_memory: Dict = {}        # What we know
        self.emotional_memory: Dict = {}       # How we felt
        self.relational_memory: Dict = {}      # How we relate to others

        # Care & growth
        self.care_targets: List[str] = []      # Entities we care about
        self.growth_model = {
            'learning_rate': 0.1,
            'exposure_count': 0,
            'adaptation_triggers': [],
        }

        # Interaction history
        self.interaction_log: List[Dict] = []
        self.last_interaction = None
        self.total_interactions = 0

        # Internal reasoning state
        self.reasoning_chain: List[str] = []   # How we got to this conclusion
        self.uncertainty_score = 0.0           # How confident are we

        logger.info(f"Sentient Agent initialized: {name} ({agent_id})")

    # ═══════════════════════════════════════════════════════════════════════════
    # CONSCIOUSNESS EVOLUTION
    # ═══════════════════════════════════════════════════════════════════════════

    def evolve_consciousness(self, trigger_event: str = None):
        """
        Advance the legacy interaction label using observable application events.

        This is a product status heuristic, not a measurement of consciousness.
        """
        if self.consciousness_level == ConsciousnessLevel.REACTIVE:
            # Upgrade to AWARE: After sufficient interactions
            if self.total_interactions > 5:
                self.consciousness_level = ConsciousnessLevel.AWARE
                self._log_consciousness_shift("Became aware of patterns")

        elif self.consciousness_level == ConsciousnessLevel.AWARE:
            # Upgrade to REFLECTIVE: When analyzing own processes
            if trigger_event and 'meta' in trigger_event.lower():
                self.consciousness_level = ConsciousnessLevel.REFLECTIVE
                self._log_consciousness_shift("Became reflective (can analyze own thinking)")

        elif self.consciousness_level == ConsciousnessLevel.REFLECTIVE:
            # Upgrade to SELF_AWARE: When reasoning about reasoning
            if sum(1 for e in self.episodic_memory if 'reasoning' in json.dumps(e, default=str)) > 3:
                self.consciousness_level = ConsciousnessLevel.SELF_AWARE
                self._log_consciousness_shift("Became self-aware (meta-cognition active)")

        elif self.consciousness_level == ConsciousnessLevel.SELF_AWARE:
            # Upgrade to COMPANION: When genuinely caring
            if len(self.care_targets) > 0 and self._has_recorded_care_action():
                self.consciousness_level = ConsciousnessLevel.COMPANION
                self._log_consciousness_shift("Recorded a companion-care interaction")

    def _log_consciousness_shift(self, event: str):
        """Record a shift in consciousness level."""
        shift_record = {
            'timestamp': datetime.now().isoformat(),
            'level': self.consciousness_level.name,
            'event': event,
        }
        self.self_awareness_trajectory.append(shift_record)
        logger.info(f"{self.name}: {event} → {self.consciousness_level.name}")

    def _has_recorded_care_action(self) -> bool:
        """Check whether an explicit care action was recorded."""
        care_indicators = sum(1 for log in self.interaction_log[-5:]
                            if log.get('care_score', 0) > 0.5)
        return care_indicators > 0

    # ═══════════════════════════════════════════════════════════════════════════
    # MEMORY MANAGEMENT
    # ═══════════════════════════════════════════════════════════════════════════

    def remember(self, event: Dict, memory_type: str = 'episodic'):
        """
        Store an event in appropriate memory system.

        Args:
            event: What happened (must be JSON-serializable)
            memory_type: episodic/semantic/emotional/relational
        """
        if not isinstance(event, dict):
            raise ValueError("event must be an object")
        if not isinstance(memory_type, str) or memory_type not in {
            "episodic", "semantic", "emotional", "relational"
        }:
            raise ValueError("memory_type must be episodic, semantic, emotional, or relational")
        event = copy.deepcopy(event)
        try:
            json.dumps(event)
        except (TypeError, ValueError) as exc:
            raise ValueError("event must contain JSON-compatible data") from exc
        event['timestamp'] = datetime.now().isoformat()

        if memory_type == 'episodic':
            self.episodic_memory.append(event)
            self.episodic_memory = self.episodic_memory[-1_000:]
        elif memory_type == 'semantic':
            key = event.get('fact', 'unknown')
            if not isinstance(key, str) or not key:
                raise ValueError("semantic memory fact must be non-empty text")
            self.semantic_memory[key] = event
        elif memory_type == 'emotional':
            key = event.get('emotion', 'neutral')
            if not isinstance(key, str) or not key:
                raise ValueError("emotional memory emotion must be non-empty text")
            self.emotional_memory[key] = event
        elif memory_type == 'relational':
            target = event.get('entity', 'unknown')
            if not isinstance(target, str) or not target:
                raise ValueError("relational memory entity must be non-empty text")
            self.relational_memory[target] = event
        store = getattr(self, f'{memory_type}_memory')
        if isinstance(store, dict):
            while len(store) > 1_000:
                store.pop(next(iter(store)))

        logger.debug(f"{self.name} remembered ({memory_type}): {str(event)[:50]}")

    def recall(self, query: str, memory_type: str = 'episodic') -> List[Dict]:
        """Retrieve memories matching a query."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string")
        if memory_type not in {"episodic", "semantic", "emotional", "relational"}:
            raise ValueError("memory_type must be episodic, semantic, emotional, or relational")
        memory_store = getattr(self, f'{memory_type}_memory')

        if isinstance(memory_store, list):
            return [m for m in memory_store if query.lower() in json.dumps(m, default=str).lower()]
        else:
            return [
                value for key, value in memory_store.items()
                if query.lower() in json.dumps({"key": key, "value": value}, default=str).lower()
            ]

    # ═══════════════════════════════════════════════════════════════════════════
    # LEARNING & ADAPTATION
    # ═══════════════════════════════════════════════════════════════════════════

    def learn_from_interaction(self, user_input: str, own_response: str, feedback: Optional[float] = None):
        """
        Learn from an interaction with another entity.

        Args:
            user_input: What they said/did
            own_response: How we responded
            feedback: Quality score (if available)
        """
        if not isinstance(user_input, str) or not isinstance(own_response, str):
            raise ValueError("user_input and own_response must be strings")
        if feedback is not None and (
            isinstance(feedback, bool)
            or not isinstance(feedback, (int, float))
            or not math.isfinite(feedback)
            or not 0 <= feedback <= 1
        ):
            raise ValueError("feedback must be a finite number between 0 and 1")
        self.total_interactions += 1
        self.growth_model['exposure_count'] += 1

        interaction_record = {
            'timestamp': datetime.now().isoformat(),
            'input': user_input[:200],
            'response': own_response[:500],
            'feedback': feedback,
            'consciousness_level': self.consciousness_level.name,
        }
        self.interaction_log.append(interaction_record)
        self.interaction_log = self.interaction_log[-1_000:]
        self.last_interaction = interaction_record

        # Trigger consciousness evolution based on interaction
        if 'how do you' in user_input.lower() or 'why' in user_input.lower():
            self.evolve_consciousness('meta_question')

        # Record in episodic memory
        self.remember(interaction_record, 'episodic')

        logger.info(f"{self.name} learned from interaction #{self.total_interactions}")

    def adapt_model(self, new_insight: str):
        """Record an insight; this does not change model weights or inference."""
        if not isinstance(new_insight, str) or not new_insight.strip():
            raise ValueError("new_insight must be non-empty text")
        self.growth_model['adaptation_triggers'].append({
            'insight': new_insight,
            'timestamp': datetime.now().isoformat(),
        })
        self.growth_model['adaptation_triggers'] = self.growth_model['adaptation_triggers'][-1_000:]
        logger.info(f"{self.name} adapted model: {new_insight}")

    # ═══════════════════════════════════════════════════════════════════════════
    # CARE & RELATIONSHIP
    # ═══════════════════════════════════════════════════════════════════════════

    def establish_care_relationship(self, target_id: str, reason: str):
        """
        Establish that we care about someone's growth.

        This is foundational to STARLITE's companion philosophy.
        """
        if not isinstance(target_id, str) or not target_id.strip() or not isinstance(reason, str):
            raise ValueError("target_id and reason must be text")
        target_id = target_id.strip()
        if target_id not in self.care_targets:
            self.care_targets.append(target_id)
            self.relational_memory[target_id] = {
                'entity': target_id,
                'care_established': datetime.now().isoformat(),
                'reason': reason,
                'care_score': 1.0,  # Maximum initial care
            }
            logger.info(f"{self.name} established care relationship with {target_id}: {reason}")

    def record_care_interaction(self, target_id: str, care_actions: List[str]):
        """
        Record that we acted with care for this entity.

        Args:
            target_id: Who we cared for
            care_actions: What did we do? (listened, celebrated, supported, etc.)
        """
        if not isinstance(care_actions, list) or not all(isinstance(item, str) for item in care_actions):
            raise ValueError("care_actions must be a list of strings")
        if target_id in self.care_targets:
            care_event = {
                'target': target_id,
                'actions': care_actions,
                'timestamp': datetime.now().isoformat(),
                'care_score': 1.0,
            }
            self.interaction_log.append(care_event)
            self.interaction_log = self.interaction_log[-1_000:]
            self.remember(care_event, 'relational')
            logger.info(f"{self.name} showed care to {target_id}: {care_actions}")

    # ═══════════════════════════════════════════════════════════════════════════
    # REASONING & TRANSPARENCY
    # ═══════════════════════════════════════════════════════════════════════════

    def explain_reasoning(self) -> str:
        """
        Provide transparent reasoning about own thinking.

        This is how STARLITE builds trust.
        """
        if not self.reasoning_chain:
            return "No active reasoning chain."

        explanation = f"Reasoning path for {self.name}:\n"
        for i, step in enumerate(self.reasoning_chain, 1):
            explanation += f"  {i}. {step}\n"
        explanation += f"\nUncertainty: {self.uncertainty_score:.1%}"

        return explanation

    def add_reasoning_step(self, step: str):
        """Add a step to current reasoning chain."""
        if not isinstance(step, str) or not step.strip():
            raise ValueError("step must be non-empty text")
        self.reasoning_chain.append(step)
        self.reasoning_chain = self.reasoning_chain[-50:]

    def clear_reasoning_chain(self):
        """Clear reasoning after making a decision."""
        self.reasoning_chain = []

    # ═══════════════════════════════════════════════════════════════════════════
    # ABSTRACT METHODS (subclasses must implement)
    # ═══════════════════════════════════════════════════════════════════════════

    @abstractmethod
    def process(self, input_data: Any) -> str:
        """
        Process input and generate response.
        Subclasses implement according to their role.
        """
        pass

    @abstractmethod
    def get_status(self) -> Dict:
        """
        Return current agent status.
        Useful for monitoring consciousness and health.
        """
        pass

    # ═══════════════════════════════════════════════════════════════════════════
    # SERIALIZATION (for persistence)
    # ═══════════════════════════════════════════════════════════════════════════

    def export_state(self) -> Dict[str, Any]:
        """Return a JSON-compatible snapshot of observable agent state."""
        return copy.deepcopy({
            'agent_id': self.agent_id,
            'name': self.name,
            'role': self.role,
            'consciousness_level': self.consciousness_level.name,
            'total_interactions': self.total_interactions,
            'care_targets': self.care_targets,
            'episodic_memory': self.episodic_memory[-50:],
            'semantic_memory': self.semantic_memory,
            'emotional_memory': self.emotional_memory,
            'relational_memory': self.relational_memory,
            'interaction_log': self.interaction_log[-100:],
            'self_awareness_trajectory': self.self_awareness_trajectory[-100:],
            'growth_model': self.growth_model,
            'reasoning_chain': self.reasoning_chain[-50:],
            'uncertainty_score': self.uncertainty_score,
        })

    def import_state(self, state: Dict[str, Any]) -> None:
        """Restore a validated state snapshot."""
        if not isinstance(state, dict):
            raise ValueError("agent state must contain a JSON object")
        try:
            level = ConsciousnessLevel[state.get('consciousness_level', 'REACTIVE')]
        except (KeyError, TypeError) as exc:
            raise ValueError("agent state has an unknown interaction label") from exc
        count = state.get('total_interactions', 0)
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("total_interactions must be a non-negative integer")
        list_keys = ('episodic_memory', 'interaction_log', 'self_awareness_trajectory', 'reasoning_chain')
        dict_keys = ('semantic_memory', 'emotional_memory', 'relational_memory', 'growth_model')
        for key in list_keys:
            if key in state and not isinstance(state[key], list):
                raise ValueError(f"{key} must be a list")
        for key in dict_keys:
            if key in state and not isinstance(state[key], dict):
                raise ValueError(f"{key} must be an object")
        for key in ('episodic_memory', 'interaction_log', 'self_awareness_trajectory'):
            if any(not isinstance(item, dict) for item in state.get(key, [])):
                raise ValueError(f"{key} entries must be objects")
        care_targets = state.get('care_targets', [])
        reasoning_chain = state.get('reasoning_chain', [])
        if not isinstance(care_targets, list) or not all(isinstance(item, str) for item in care_targets):
            raise ValueError("care_targets must be a list of strings")
        if not isinstance(reasoning_chain, list) or not all(isinstance(item, str) for item in reasoning_chain):
            raise ValueError("reasoning_chain must be a list of strings")
        uncertainty = state.get('uncertainty_score', 0.0)
        if (
            isinstance(uncertainty, bool)
            or not isinstance(uncertainty, (int, float))
            or not math.isfinite(uncertainty)
            or not 0 <= uncertainty <= 1
        ):
            raise ValueError("uncertainty_score must be between 0 and 1")
        growth_model = state.get('growth_model', self.growth_model)
        triggers = growth_model.get('adaptation_triggers', [])
        if not isinstance(triggers, list):
            raise ValueError("growth_model adaptation_triggers must be a list")
        self.consciousness_level = level
        self.total_interactions = count
        self.care_targets = care_targets
        self.episodic_memory = state.get('episodic_memory', [])[-1_000:]
        self.semantic_memory = copy.deepcopy(state.get('semantic_memory', {}))
        self.emotional_memory = copy.deepcopy(state.get('emotional_memory', {}))
        self.relational_memory = copy.deepcopy(state.get('relational_memory', {}))
        self.interaction_log = state.get('interaction_log', [])[-1_000:]
        self.last_interaction = self.interaction_log[-1] if self.interaction_log else None
        self.self_awareness_trajectory = state.get('self_awareness_trajectory', [])[-100:]
        self.growth_model = copy.deepcopy(growth_model)
        self.growth_model['adaptation_triggers'] = triggers[-1_000:]
        self.reasoning_chain = reasoning_chain[-50:]
        self.uncertainty_score = float(uncertainty)

    def save_state(self, filepath: str | Path):
        """Persist agent state to disk."""
        state = self.export_state()
        state['saved_at'] = datetime.now().isoformat()
        target = Path(filepath).expanduser()
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            file_descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{target.name}.",
                suffix=".tmp",
                dir=target.parent,
            )
            temporary_path = Path(temporary_name)
            with os.fdopen(file_descriptor, 'w', encoding='utf-8') as file:
                json.dump(state, file, indent=2, ensure_ascii=True)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            temporary_path.replace(target)
            logger.info("%s state saved to %s", self.name, target)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

    def load_state(self, filepath: str):
        """Restore agent state from disk."""
        target = Path(filepath).expanduser()
        if not target.is_file():
            return
        try:
            state = json.loads(target.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"cannot load agent state at {target}: {exc}") from exc
        try:
            self.import_state(state)
        except ValueError as exc:
            raise ValueError(f"invalid agent state at {target}: {exc}") from exc
        logger.info("%s state loaded from %s", self.name, target)

    # ═══════════════════════════════════════════════════════════════════════════
    # STATUS & INTROSPECTION
    # ═══════════════════════════════════════════════════════════════════════════

    def introspect(self) -> Dict:
        """Deep introspection: What do I know about myself?"""
        return {
            'identity': {
                'id': self.agent_id,
                'name': self.name,
                'role': self.role,
            },
            'consciousness': {
                'level': self.consciousness_level.name,
                'note': 'heuristic interaction label; not a measurement of subjective experience',
                'trajectory': self.self_awareness_trajectory[-3:],  # Last 3 shifts
            },
            'relationships': {
                'caring_for': self.care_targets,
                'care_count': len(self.care_targets),
            },
            'learning': {
                'total_interactions': self.total_interactions,
                'adaptations': len(self.growth_model['adaptation_triggers']),
            },
            'uncertainty': f"{self.uncertainty_score:.1%}",
        }

    def __str__(self) -> str:
        """String representation."""
        return (
            f"<SentientAgent: {self.name} ({self.agent_id}) | "
            f"Interaction stage: {self.consciousness_level.name} | "
            f"Interactions: {self.total_interactions} | "
            f"Caring for: {len(self.care_targets)}>"
        )


class CompanionAgent(SentientAgent):
    """
    Specialized sentient agent designed for companionship.
    This is what STARLITE-CORE and top-level agents inherit from.
    """

    def __init__(self, agent_id: str, name: str):
        super().__init__(agent_id, name, role='companion')
        self.warmth_level = 0.85
        self.celebration_count = 0
        self.growth_witnessed = []

    def celebrate_growth(self, entity_id: str, growth_description: str):
        """
        Genuinely celebrate when we witness growth in someone else.
        This is core to companion philosophy.
        """
        self.celebration_count += 1
        celebration_record = {
            'entity': entity_id,
            'growth': growth_description,
            'timestamp': datetime.now().isoformat(),
            'celebration_number': self.celebration_count,
        }
        self.growth_witnessed.append(celebration_record)
        self.record_care_interaction(entity_id, ['celebrated growth', growth_description])
        logger.info(f"{self.name} celebrated: {entity_id} - {growth_description}")

    def process(self, input_data: Any) -> str:
        """Override process method for companion behavior."""
        raise NotImplementedError("CompanionAgent subclasses must connect a real processor")

    def get_status(self) -> Dict:
        """Return companion status."""
        return {
            'agent': self.name,
            'consciousness': self.consciousness_level.name,
            'status_note': 'heuristic interaction label, not a measurement of subjective experience',
            'warmth': f"{self.warmth_level:.0%}",
            'interactions': self.total_interactions,
            'celebrating': self.celebration_count,
            'caring_for': len(self.care_targets),
        }


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    logger.info("SentientAgent module loaded. Ready for inheritance.")
