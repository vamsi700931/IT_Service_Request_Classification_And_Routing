import unittest
from pydantic import ValidationError

from schemas.recommender import RecommenderOutput
from schemas.common import SupportTeam, EscalationRecipient


class TestRecommenderSchema(unittest.TestCase):

    def make_output(
        self,
        assigned_team=SupportTeam.SOFTWARE_SUPPORT,
        escalation_required=False,
        escalation_recipient=EscalationRecipient.NONE,
    ):
        return RecommenderOutput(
            request_id="REQ-1001",
            assigned_team=assigned_team,
            recommended_action=(
                "Review the application error and check "
                "the relevant application logs."
            ),
            escalation_recipient=escalation_recipient,
            escalation_required=escalation_required,
            confidence=0.90,
        )

    def test_valid_recommendation_without_escalation(self):
        result = self.make_output()
        self.assertEqual(
            result.assigned_team,
            SupportTeam.SOFTWARE_SUPPORT
        )

    def test_p1_escalation_to_incident_manager(self):
        result = self.make_output(
            escalation_required=True,
            escalation_recipient=EscalationRecipient.INCIDENT_MANAGER,
        )
        self.assertEqual(
            result.escalation_recipient,
            EscalationRecipient.INCIDENT_MANAGER
        )

    def test_p2_escalation_to_support_team_lead(self):
        result = self.make_output(
            escalation_required=True,
            escalation_recipient=EscalationRecipient.SUPPORT_TEAM_LEAD,
        )
        self.assertEqual(
            result.escalation_recipient,
            EscalationRecipient.SUPPORT_TEAM_LEAD
        )

    def test_escalation_without_recipient_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_output(escalation_required=True)

    def test_recipient_without_escalation_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_output(
                escalation_required=False,
                escalation_recipient=EscalationRecipient.SUPPORT_TEAM_LEAD,
            )

    def test_other_category_team_can_receive_p2_escalation(self):
        result = self.make_output(
            assigned_team=SupportTeam.IT_SERVICE_DESK,
            escalation_required=True,
            escalation_recipient=EscalationRecipient.SUPPORT_TEAM_LEAD,
        )
        self.assertEqual(
            result.assigned_team,
            SupportTeam.IT_SERVICE_DESK
        )


if __name__ == "__main__":
    unittest.main()