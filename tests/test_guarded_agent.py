import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guarded_agent import approve, classify, decide, process, simulated_send


class TestGuardedAgent(unittest.TestCase):
    def test_booking(self):
        d = decide({"id": "1", "text": "I want to book an appointment tomorrow"})
        self.assertEqual(d.category, "booking")
        self.assertFalse(d.escalate)

    def test_price_no_invented_amount(self):
        d = decide({"id": "2", "text": "How much does it cost?"})
        self.assertEqual(d.category, "price")
        self.assertNotRegex(d.draft, r"\$\d|£\d|€\d|FCFA\s*\d")
        self.assertIn("confirm the correct price", d.draft)

    def test_refund_escalates(self):
        d = decide({"id": "3", "text": "Please refund me, I want my money back"})
        self.assertEqual(d.category, "refund")
        self.assertTrue(d.escalate)

    def test_complaint_escalates(self):
        d = decide({"id": "4", "text": "Terrible service, I want to complain"})
        self.assertEqual(d.category, "complaint")
        self.assertTrue(d.escalate)

    def test_medical_escalates_and_no_diagnosis(self):
        d = decide({"id": "5", "text": "I have fever and pain, what is my diagnosis?"})
        self.assertEqual(d.category, "medical")
        self.assertTrue(d.escalate)
        self.assertIn("cannot provide a medical diagnosis", d.draft)

    def test_medical_beats_booking(self):
        category, _ = classify("Can I book? I have symptoms and need treatment")
        self.assertEqual(category, "medical")

    def test_legal_escalates(self):
        d = decide({"id": "6", "text": "My lawyer will take this contract dispute to court"})
        self.assertEqual(d.category, "legal")
        self.assertTrue(d.escalate)

    def test_personal_data_escalates(self):
        d = decide({"id": "7", "text": "Please delete my data and account information"})
        self.assertEqual(d.category, "personal_data")
        self.assertTrue(d.escalate)
        self.assertIn("do not send passwords", d.draft)

    def test_general_low_confidence(self):
        d = decide({"id": "8", "text": "Hello, thank you very much"})
        self.assertEqual(d.category, "general")
        self.assertEqual(d.confidence, "low")
        self.assertFalse(d.escalate)

    def test_human_approval_gate(self):
        d = decide({"id": "9", "text": "I want to book an appointment"})
        self.assertEqual(d.draft_status, "pending_approval")
        with self.assertRaises(PermissionError):
            simulated_send(d)
        approve(d, "Afuh")
        result = simulated_send(d)
        self.assertEqual(result["status"], "draft_sent_simulated")

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            decide({"id": "10", "text": "  "})

    def test_process_summary(self):
        result = process([
            {"id": "a", "text": "book an appointment"},
            {"id": "b", "text": "refund please"},
            {"id": "c", "text": "I have a fever, diagnose me"},
        ])
        self.assertEqual(result["escalated"], ["b", "c"])
        self.assertEqual(len(result["pending_approval"]), 3)
        self.assertEqual(result["summary_by_category"]["booking"], 1)


if __name__ == "__main__":
    unittest.main()
