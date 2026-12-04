# IT Service Desk - Business Rules

## 1. Project Context

This project simulates a corporate IT Service Desk that receives employee IT support requests and classifies, prioritises, and routes them to the appropriate support team.

All employee requests and examples used in this project will be synthetic. No real employee names, credentials, personal information, or confidential organisational data will be used.

## 2. Issue Categories and Routing

| Category | Description | Support Team |
|---|---|---|
| Software | Application errors, crashes, installation and configuration issues | Software Support |
| Hardware | Laptop, desktop, keyboard, mouse, monitor and printer issues | Desktop Support |
| Network | Wi-Fi, VPN, connectivity and network outages | Network Support |
| Access | Password resets, account lockouts and access permissions | Identity and Access Management |
| Other | Requests that do not fit the defined categories | IT Service Desk |

## 3. Priority Classification

### P1 - Critical
Critical business services are unavailable across the organisation, or a major business disruption is occurring. Requires immediate escalation.

### P2 - High
Multiple employees or an important business function are significantly affected. Requires expedited handling.

### P3 - Medium
An individual employee is affected, with limited business impact or an available workaround. Handled through the normal support queue.

### P4 - Low
Routine service requests or minor inconveniences with no significant business disruption. Can be scheduled.

Priority must be determined using business impact, affected users, service criticality, urgency and workaround availability. Keywords alone must never determine priority.

## 4. Escalation Rules

| Priority | Escalation |
|---|---|
| P1 | Immediate escalation to Incident Manager and relevant on-call support team |
| P2 | High-priority queue and support team lead notification |
| P3 | Normal support queue |
| P4 | Routine or scheduled service queue |

## 5. Prompt Responsibilities

1. Information Extractor: Extract structured request details, symptoms, affected service, business impact, urgency and missing information. Never invent missing facts.
2. Category Classifier: Assign exactly one approved issue category.
3. Priority Classifier: Assign P1, P2, P3 or P4 using the priority rules.
4. Team and Action Recommender: Recommend the responsible support team and next action using the classification and priority.

## 6. Data Handling

The project uses a realistic simulated corporate IT Service Desk process and synthetic employee requests. No real employee or confidential organisational data is included.

## 7. General Decision Rules

- Use only the approved categories, priorities and support teams.
- Do not invent employee details, symptoms, affected users or business impact.
- Treat missing or ambiguous information explicitly.
- Do not automatically assign P1 based only on urgent wording.
- Requests outside IT support scope must be identified rather than forced into an incorrect classification.
- Recommendations must be consistent with the category, priority and escalation rules.
