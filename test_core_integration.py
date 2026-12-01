import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core.agi_core import AGISystem
from core.mining_engine import MiningDisabledError, NexusController
from core.sentient_agent import CompanionAgent
from core.starlite_agi_integration import STARLITEIntegrationCore
from core.twins_link import run_siamese_twins
from core.zero_core import ZeroAGI
from core.zero_wrapper import ZeroAgentWrapper
from starlite_brain import MEMORY_TYPES, StarliteBrain, main as starlite_main


class FakeAgent:
    def __init__(self):
        self.calls = []

    def chat(self, prompt, history=None):
        self.calls.append({"prompt": prompt, "history": history})
        return f"STARLITE response {len(self.calls)}"


class StarliteBrainIntegrationTests(unittest.TestCase):
    def test_chat_uses_saved_context_and_persists_conversation(self):
        with tempfile.TemporaryDirectory() as directory:
            memory_path = Path(directory) / "state.json"
            model = FakeAgent()
            brain = StarliteBrain(
                device_id="samsung-galaxy-tab-a9-plus",
                memory_path=memory_path,
                agent=model,
            )
            brain.remember("The user prefers concise project updates.", memory_type="semantic")

            self.assertEqual(brain.chat("Continue the project update."), "STARLITE response 1")
            self.assertEqual(brain.get_status()["companion"]["interactions"], 1)
            self.assertIn("The user prefers concise project updates.", model.calls[0]["prompt"])
            self.assertIn("fallible data", model.calls[0]["prompt"])
            self.assertEqual(model.calls[0]["history"], [])

            restored = StarliteBrain(memory_path=memory_path, agent=model)
            self.assertEqual(restored.get_status()["companion"]["interactions"], 1)
            self.assertEqual(restored.recall("semantic")[0]["note"], "The user prefers concise project updates.")
            self.assertEqual(restored.chat("What did I ask?"), "STARLITE response 2")
            self.assertEqual(restored.get_status()["companion"]["interactions"], 2)
            self.assertEqual(
                model.calls[1]["history"],
                [
                    {"role": "user", "content": "Continue the project update."},
                    {"role": "assistant", "content": "STARLITE response 1"},
                ],
            )

    def test_legacy_state_without_memory_banks_is_migrated(self):
        with tempfile.TemporaryDirectory() as directory:
            memory_path = Path(directory) / "legacy.json"
            memory_path.write_text(json.dumps({
                "identity": "legacy STARLITE",
                "memories": [{"note": "old memory", "memory_type": "relational"}],
                "history": [],
            }), encoding="utf-8")
            brain = StarliteBrain(memory_path=memory_path, agent=FakeAgent())
            self.assertEqual(brain.recall("relational")[0]["note"], "old memory")
            self.assertEqual(brain.export_state()["identity"], "legacy STARLITE")

    def test_import_state_rebuilds_banks_and_rejects_malformed_records(self):
        with tempfile.TemporaryDirectory() as directory:
            brain = StarliteBrain(memory_path=Path(directory) / "state.json", agent=FakeAgent())
            brain.import_state({
                "memories": [{"note": "portable memory", "memory_type": "semantic"}],
                "history": [],
            })
            self.assertEqual(brain.recall("semantic")[0]["note"], "portable memory")
            with self.assertRaisesRegex(ValueError, "text note"):
                brain.import_state({"memories": [{"note": 17}], "history": []})

    def test_memory_and_input_limits_are_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            brain = StarliteBrain(memory_path=Path(directory) / "state.json", agent=FakeAgent())
            for memory_type in MEMORY_TYPES:
                brain.remember(f"{memory_type} note", memory_type)
            self.assertEqual(len(brain.recall(limit=4)), 4)
            with self.assertRaises(ValueError):
                brain.remember(" ")
            with self.assertRaises(ValueError):
                brain.recall(limit=0)
            with self.assertRaises(ValueError):
                brain.chat("")

    def test_memory_file_is_created_on_demand_with_private_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            memory_path = Path(directory) / "nested" / "state.json"
            brain = StarliteBrain(memory_path=memory_path, agent=FakeAgent())
            self.assertFalse(memory_path.parent.exists())
            brain.remember("private note")
            self.assertTrue(memory_path.is_file())
            if os.name == "posix":
                self.assertEqual(memory_path.stat().st_mode & 0o777, 0o600)

    def test_failed_conversation_save_does_not_advance_companion_state(self):
        with tempfile.TemporaryDirectory() as directory:
            brain = StarliteBrain(memory_path=Path(directory) / "state.json", agent=FakeAgent())
            with patch.object(brain, "_save", side_effect=OSError("disk full")):
                with self.assertRaisesRegex(OSError, "disk full"):
                    brain.chat("Remember this interaction.")
            self.assertEqual(brain.get_status()["companion"]["interactions"], 0)
            self.assertEqual(brain.export_state()["history"], [])

    def test_memory_search_prefers_relevant_notes_and_obeys_context_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            brain = StarliteBrain(memory_path=Path(directory) / "state.json", agent=FakeAgent())
            brain.remember("I prefer Python as my programming language.")
            brain.remember("I enjoy hiking on weekends.", memory_type="episodic")

            results = brain.search_memory(
                "Which programming language do I prefer?",
                limit=8,
                max_total_chars=80,
            )

            self.assertIn("Python", results[0]["content"])
            self.assertLessEqual(sum(len(item["content"]) for item in results), 80)

    def test_zero_plans_request_flags_high_stakes_topic_and_persists_status(self):
        with tempfile.TemporaryDirectory() as directory:
            model = FakeAgent()
            zero = ZeroAGI(state_dir=directory, agent=model)

            result = zero.process("Compare investment options for my retirement.")

            self.assertEqual(result["task_type"], "research")
            self.assertIn("financial", result["risk_flags"])
            self.assertTrue(result["requires_caution"])
            self.assertTrue(result["plan"])
            self.assertEqual(result["output"], "STARLITE response 1")
            self.assertNotIn("confidence", result)

            restored = ZeroAGI(state_dir=directory, agent=model)
            self.assertEqual(restored.get_status()["requests_analyzed"], 1)

    def test_zero_wrapper_uses_the_real_pipeline(self):
        wrapper = ZeroAgentWrapper(core=ZeroAGI(agent=FakeAgent()))
        result = wrapper.think_and_act("How do I organize these files?")
        self.assertEqual(result["source_agent"], "ZERO")
        self.assertEqual(result["task_type"], "plan")
        self.assertEqual(result["final_response"], "STARLITE response 1")

    @patch("starlite_brain.StarliteAgent")
    @patch("starlite_brain.StarliteBrain")
    @patch("sys.argv", ["starlite_brain.py", "prompt"])
    def test_cli_reports_memory_io_errors(self, brain_class, _agent_class):
        brain_class.return_value.chat.side_effect = OSError("disk full")
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
            starlite_main()
        self.assertEqual(error.exception.code, 1)
        self.assertIn("starlite error> disk full", stderr.getvalue())

    def test_legacy_agi_call_shape_uses_the_supported_brain(self):
        with tempfile.TemporaryDirectory() as directory:
            model = FakeAgent()
            brain = StarliteBrain(memory_path=Path(directory) / "state.json", agent=model)
            agi = AGISystem(agent_id="compat-test", brain=brain)
            self.assertEqual(agi(text=["first line", "second line"]), "STARLITE response 1")
            self.assertIn("first line\\nsecond line", model.calls[0]["prompt"])
            self.assertEqual(agi.get_status()["companion"]["interactions"], 1)
            with self.assertRaises(NotImplementedError):
                agi(text="describe this", image=["image.png"])

    @patch("core.twins_link.StarliteAgent")
    def test_twin_review_runs_two_local_model_passes(self, agent_class):
        primary = Mock()
        reviewer = Mock()
        primary.chat.return_value = "Draft answer"
        reviewer.chat.return_value = "Review found one missing caveat."
        agent_class.side_effect = [primary, reviewer]

        result = run_siamese_twins("Explain the design.", "starlite-infinity", "aurora")

        self.assertEqual(result, ("Draft answer", "Review found one missing caveat."))
        review_prompt = reviewer.chat.call_args.args[0]
        self.assertIn("Explain the design.", review_prompt)
        self.assertIn("Draft answer", review_prompt)
        self.assertIn("AURORA", agent_class.call_args_list[1].kwargs["system_prompt"])

    def test_retired_mining_engine_fails_closed(self):
        with self.assertRaisesRegex(MiningDisabledError, "retired"):
            NexusController()

    def test_integration_status_reports_only_verified_host_facts(self):
        with tempfile.TemporaryDirectory() as directory:
            brain = StarliteBrain(memory_path=Path(directory) / "state.json", agent=FakeAgent())
            integration = STARLITEIntegrationCore(brain=brain)
            status = integration.get_system_status()
            self.assertTrue(status["system"]["host_initialized"])
            self.assertEqual(status["system"]["model_availability"], "unverified until a request succeeds")
            self.assertEqual(status["tools"]["policy"], "repository-scoped and read-only")


class CompanionAgentPersistenceTests(unittest.TestCase):
    def test_state_round_trips_and_rejects_invalid_memory_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "nested" / "agent.json"
            companion = CompanionAgent(agent_id="test-agent", name="STARLITE")
            companion.learn_from_interaction("How do you organize projects?", "I use clear folders.")
            companion.save_state(state_path)

            restored = CompanionAgent(agent_id="test-agent", name="STARLITE")
            restored.load_state(str(state_path))
            self.assertEqual(restored.get_status()["interactions"], 1)
            self.assertEqual(restored.interaction_log[0]["input"], "How do you organize projects?")
            with self.assertRaisesRegex(ValueError, "semantic memory fact"):
                restored.remember({"fact": ["not", "a", "key"]}, "semantic")

    def test_state_loader_rejects_unknown_interaction_label(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "agent.json"
            state_path.write_text(json.dumps({"consciousness_level": "sentient"}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown interaction label"):
                CompanionAgent(agent_id="test-agent", name="STARLITE").load_state(str(state_path))


if __name__ == "__main__":
    unittest.main()
