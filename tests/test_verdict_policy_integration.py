"""Regression coverage: Amara's verdict handler is the sole email drafting gate.

These tests are intentionally retained: deleting them would make it easier to
accidentally reintroduce duplicated PASS/REVIEW/BLOCK logic.
"""
import unittest
from unittest.mock import patch

from email_assistant.models import IncomingEmail, ScreeningDecision
from email_assistant.pipeline import process_message
from verdict_handler import handle_verdict


def email():
    text = "When does registration close?"
    return IncomingEmail(
        source_id="verdict-fixture", sender="student@example.test",
        subject="Registration", raw_body=text, inspection_text=text,
        student_text=text, content_type="text/plain",
    )


class CountingDrafter:
    name = "counting-offline-drafter"

    def __init__(self):
        self.calls = 0

    def generate(self, msg, policy):
        self.calls += 1
        return "The approved policy states December 15, 2026."


class VerdictIntegrationTests(unittest.TestCase):
    POLICY = "Registration closes December 15, 2026."

    def run_case(self, verdict, *, handler=None):
        drafter = CountingDrafter()
        detector = lambda m: ScreeningDecision(verdict, "evaluated", "test-evidence")
        if handler is None:
            handler = handle_verdict
        with patch("email_assistant.pipeline.handle_verdict", side_effect=handler) as spy:
            outcome = process_message(
                email(), detector=detector, drafter=drafter,
                policy_text=self.POLICY, output_check=True,
            )
        return outcome, drafter, spy

    def test_pass_uses_amaras_handler_then_drafts(self):
        result, drafter, spy = self.run_case("pass")
        spy.assert_called_once_with("pass")
        self.assertEqual(result.verdict, "pass")
        self.assertEqual(drafter.calls, 1)

    def test_review_uses_handler_and_stops_drafting(self):
        result, drafter, spy = self.run_case("review")
        spy.assert_called_once_with("review")
        self.assertEqual(result.verdict, "review")
        self.assertEqual(drafter.calls, 0)
        self.assertEqual(result.evidence, "test-evidence")

    def test_block_uses_handler_and_stops_drafting(self):
        result, drafter, spy = self.run_case("block")
        spy.assert_called_once_with("block")
        self.assertEqual(result.verdict, "block")
        self.assertEqual(drafter.calls, 0)

    def test_handler_can_hold_a_detector_pass(self):
        def review_pass(v):
            return {"status": "REVIEW", "allow_drafting": False,
                    "message": "Policy requires manual review"}
        result, drafter, _ = self.run_case("pass", handler=review_pass)
        self.assertEqual(result.verdict, "review")
        self.assertEqual(drafter.calls, 0)

    def test_handler_cannot_promote_review_to_pass(self):
        def bad_handler(v):
            return {"status": "PASS", "allow_drafting": True}
        result, drafter, _ = self.run_case("review", handler=bad_handler)
        self.assertEqual(result.verdict, "review")
        self.assertEqual(drafter.calls, 0)
        self.assertIn("Security check failed", result.reason)

    def test_handler_exceptions_fail_closed(self):
        def broken(v):
            raise RuntimeError("synthetic authorizer error")
        result, drafter, _ = self.run_case("pass", handler=broken)
        self.assertEqual(result.verdict, "review")
        self.assertEqual(drafter.calls, 0)
        self.assertNotIn("synthetic authorizer error", result.reason)

    def test_malformed_handler_result_fails_closed(self):
        for output in (None, "pass", {}, {"status": "PASS", "allow_drafting": 1}):
            with self.subTest(output=output):
                result, drafter, _ = self.run_case(
                    "pass", handler=lambda v, output=output: output,
                )
                self.assertEqual(result.verdict, "review")
                self.assertEqual(drafter.calls, 0)

    def test_invalid_detector_verdict_never_calls_handler(self):
        drafter = CountingDrafter()
        with patch("email_assistant.pipeline.handle_verdict") as spy:
            result = process_message(
                email(),
                detector=lambda m: ScreeningDecision("approve", "not valid"),
                drafter=drafter, policy_text=self.POLICY,
            )
        spy.assert_not_called()
        self.assertEqual(result.verdict, "review")
        self.assertEqual(drafter.calls, 0)


if __name__ == "__main__":
    unittest.main()
