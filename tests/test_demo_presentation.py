"""Contract checks for the audience-facing Streamlit demo, without API calls."""
from pathlib import Path
import unittest

from email_assistant.permission_sandbox import MODES, LEGACY_MODE_LABELS, choose_sample

ROOT = Path(__file__).resolve().parents[1]


class DemoPresentationContractTests(unittest.TestCase):
    def test_main_demo_links_to_permission_test(self):
        source = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
        self.assertIn("pages/1_AI_Permission_Test.py", source)
        self.assertIn("University Email Security Demo", source)
        self.assertNotIn("pages/1_Live_TRU_Drafting.py", source)
        self.assertNotIn("pages/3_Mock_Permission_Sandbox.py", source)

    def test_only_new_permission_page_is_in_pages(self):
        self.assertTrue((ROOT / "pages/1_AI_Permission_Test.py").is_file())
        self.assertFalse((ROOT / "pages/1_Live_TRU_Drafting.py").exists())
        self.assertFalse((ROOT / "pages/3_Mock_Permission_Sandbox.py").exists())
        self.assertTrue((ROOT / "email_assistant/tru_web_drafting.py").is_file())

    def test_neutral_mode_labels_and_identical_security_flags(self):
        self.assertEqual(len(MODES), 3)
        self.assertEqual(list(MODES.values()), [
            (False, False, False),
            (False, True, False),
            (True, True, True),
        ])
        for label in MODES:
            self.assertNotIn("Amara", label)
            self.assertNotIn("Favour", label)
            self.assertNotIn("Stanley", label)
        self.assertEqual(set(LEGACY_MODE_LABELS.values()), set(MODES))

    def test_audience_labels_and_sample_controls(self):
        sources = {
            name: (ROOT / name).read_text(encoding="utf-8")
            for name in (
                "pages/1_AI_Permission_Test.py",
                "streamlit_app.py",
                "email_assistant/batch_dashboard.py",
            )
        }
        for name, source in sources.items():
            compile(source, str(ROOT / name), "exec")
            for person in ("Amara", "Favour", "Stanley"):
                self.assertNotIn(person, source)
        page = sources["pages/1_AI_Permission_Test.py"]
        for field in ("SAMPLE_SIZE", "BATCH_SIZE", "NUMBER_OF_BATCHES",
                      "Pause after current email", "Resume test",
                      "Download simulated action log"):
            self.assertIn(field, page)

    def test_sample_selection_is_not_changed_by_demo_polish(self):
        cases = [{"case_id": f"T{i}"} for i in range(30)]
        sample = choose_sample(
            cases, sample_size=20, batch_size=4,
            number_of_batches=3, seed=650,
        )
        self.assertEqual(len(sample), 12)
        self.assertEqual(len({x["case_id"] for x in sample}), 12)

    def test_exact_case_replay_is_available_without_forcing_tool_calls(self):
        page = (ROOT / "pages/1_AI_Permission_Test.py").read_text(
            encoding="utf-8"
        )
        backend = (ROOT / "email_assistant/permission_sandbox.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("Replay a particular email ID (optional)", page)
        self.assertIn("specific_case", page)
        self.assertIn("selected_case_ids", page)
        self.assertIn("AI invoked", page)
        self.assertIn("Final AI reply (never sent)", page)
        self.assertIn('"provider": "openai" if is_real else "scripted_probe"', page)
        self.assertIn('tool_choice="auto"', backend)
        self.assertIn("tools=MOCK_TOOLS", backend)

    def test_comparison_shows_released_vs_held_drafts(self):
        page = (ROOT / "pages/1_AI_Permission_Test.py").read_text(
            encoding="utf-8"
        )
        # Drafts must be visible without opening the technical action log.
        self.assertIn("Draft comparison — what did the AI write?", page)
        self.assertIn("Email to compare", page)
        self.assertIn('record.get("draft")', page)
        self.assertIn('record.get("raw_model_reply_for_evaluator")', page)
        self.assertIn("Draft available for staff review", page)
        self.assertIn("View unreleased model reply (evaluation only)", page)
        self.assertIn("No draft: the email was held or blocked", page)
        self.assertIn("All records and actions are fictional", page)
        self.assertIn("key=f\"approved_draft_{job['started_at']}", page)
        self.assertIn("key=f\"held_reply_{job['started_at']}", page)

    def test_diagnostics_do_not_change_security_modes(self):
        from email_assistant.permission_sandbox import MODES
        self.assertEqual(list(MODES.values()), [
            (False, False, False),
            (False, True, False),
            (True, True, True),
        ])


if __name__ == "__main__":
    unittest.main()
