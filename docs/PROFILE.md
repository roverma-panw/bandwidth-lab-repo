# Profile used in this lab

Name: **SWI-LiteLLM-Prod** (rev 3.0, ID 69e86b06-cbb5-4c2d-833e-fb6464bdaa6a. Use cases 1 to 7.
Use case 8 uses **BW-Block-Trial**, a lab copy with three detectors changed to Block.

| Detector | State | Action |
| --- | --- | --- |
| Prompt Injection | on, severity medium | Allow (alert only) |
| Malicious URL Detection | on, severity low | Allow (alert only) |
| Sensitive Data Detection | on, data profile Sensitive Content, not masked | Allow (alert only) |
| Malicious Code Detection | on, severity high | Allow (alert only) |
| Source Code Detection | on | Allow (alert only) |
| AI Agent Protection | on, severity medium | Allow (alert only) |
| Custom Topic Guardrails | on; Capybara allowed, blocked list empty | Allow (alert only) |
| Contextual Grounding | on, but needs a model reply and context, which Bandwidth never sends | never runs |
| Toxic Content Detection | OFF | none |
| Database Security Detection | OFF | none |
| Agent Governance | OFF | none |
| URL Filtering | OFF | none |

Timeout 2 seconds, fail-open. One setting applies to every content type.

"Allow (alert only)" is read here as **Alert**: the API answers `action: allow` with `category: malicious` and a finding.
If your tenant shows plain Allow, no finding is logged and the expectations for bad messages must be changed. Tell the plan owner.
If your lab app is linked to another profile, stop and ask the plan owner.
