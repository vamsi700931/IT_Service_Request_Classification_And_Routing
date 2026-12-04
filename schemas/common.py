
from enum import Enum


class IssueCategory(str, Enum):
    SOFTWARE = "SOFTWARE"
    HARDWARE = "HARDWARE"
    NETWORK = "NETWORK"
    ACCESS = "ACCESS"
    OTHER = "OTHER"


class Priority(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class RequestScope(str, Enum):
    IN_SCOPE = "IN_SCOPE"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"


class BusinessImpact(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class Urgency(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class SupportTeam(str, Enum):
    SOFTWARE_SUPPORT = "Software Support"
    DESKTOP_SUPPORT = "Desktop Support"
    NETWORK_SUPPORT = "Network Support"
    IAM = "Identity and Access Management"
    IT_SERVICE_DESK = "IT Service Desk"


class EscalationRecipient(str, Enum):
    INCIDENT_MANAGER = "Incident Manager"
    SUPPORT_TEAM_LEAD = "Support Team Lead"
    NONE = "None"
