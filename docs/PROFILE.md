# Profile used in this plan

Name: **SWI-LiteLLM-Prod**. It is already set up in production and is the same for every use case. Do not change it while testing.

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
If the app you use is linked to another profile, stop and ask the plan owner.
