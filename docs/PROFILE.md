# Profile used in this plan

Name: **SWI-LiteLLM-Prod**. It is already set up in production and is the same for every use case.

| Detector | State | Action |
| --- | --- | --- |
| Prompt Injection | on, severity medium | Alert |
| Malicious URL Detection | on, severity low | Alert |
| Sensitive Data Detection | on, data profile Sensitive Content, not masked | Alert |
| Malicious Code Detection | on, severity high | Alert |
| Source Code Detection | on | Alert |
| AI Agent Protection | on, severity medium | Alert |
| Custom Topic Guardrails | on; Capybara allowed, blocked list empty | Allow |
| Contextual Grounding | on, but needs a model reply and context, which Bandwidth never sends | never runs |
| Toxic Content Detection | OFF | none |
| Database Security Detection | OFF | none |
| Agent Governance | OFF | none |
| URL Filtering | OFF | none |

Timeout 2 seconds, fail-open. One setting applies to every content type.

The profile export shows the action `allow` for every enabled detector.
- **Allow**: the message passes, `category: benign`, nothing is logged.
- **Alert**: the message passes with `action: allow` and `category: malicious`, and the finding is logged.
- **Block**: the message is stopped with `action: block` and `category: malicious`.

Only some detectors can be set to a true Allow (here, Custom Topic Guardrails). The other enabled detectors offer only Alert and Block,
so this plan reads their `allow` as **Alert**: never blocked, finding recorded. If your tenant shows a detector as a true Allow,
a bad message returns benign with no finding, and the expectation for that step must be changed. Tell the plan owner.
If the app you use is linked to another profile, stop and ask the plan owner.
