import unittest
from pydantic import ValidationError

from schemas.priority import PriorityOutput
from schemas.common import Priority


class TestPrioritySchema(unittest.TestCase):

    def make_output(self, priority, escalation_required):
        return PriorityOutput(
            request_id="REQ-1001",
            priority=priority,
            rationale="The request impact and urgency justify this priority.",
            escalation_required=escalation_required,
            confidence=0.90,
        )

    def test_p1_requires_escalation(self):
        result = self.make_output(Priority.P1, True)
        self.assertEqual(result.priority, Priority.P1)

    def test_p1_without_escalation_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_output(Priority.P1, False)

    def test_p2_requires_escalation(self):
        result = self.make_output(Priority.P2, True)
        self.assertEqual(result.priority, Priority.P2)

    def test_p2_without_escalation_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_output(Priority.P2, False)

    def test_p3_without_escalation_is_valid(self):
        result = self.make_output(Priority.P3, False)
        self.assertEqual(result.priority, Priority.P3)

    def test_p3_with_escalation_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_output(Priority.P3, True)

    def test_p4_without_escalation_is_valid(self):
        result = self.make_output(Priority.P4, False)
        self.assertEqual(result.priority, Priority.P4)

    def test_p4_with_escalation_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_output(Priority.P4, True)


if __name__ == "__main__":
    unittest.main()