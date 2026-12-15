# Profile used in this plan

Name: **SWI-LiteLLM-Prod**. It is already set up in production and is the same for every use case.

| Detector | Mode and settings | Action |
| --- | --- | --- |
| Prompt Injection | Standard mode, severity medium | Alert |
| Malicious URL Detection | Basic mode, severity low, default URL category malicious, category lists empty | Alert |
| Sensitive Data Detection | data profile Sensitive Content, not masked | Alert |
| Malicious Code Detection | severity high | Alert |
| Source Code Detection | severity high | Alert |
| AI Agent Protection | severity medium | Alert |
| Custom Topic Guardrails | topic Capybara, severity medium | Alert |
| Toxic Content Detection | not configured | none |
| Database Security Detection | not configured | none |
| Contextual Grounding | not configured | none |

Full conversation inspection is off. Content is not masked in storage. Detection time limit 2 seconds; if Prisma AIRS does not answer in time the message is allowed.

Alert: the message passes with `action: allow` and `category: malicious`, and the finding is logged. Nothing in this profile is set to Block, so nothing is blocked.
Prompt Injection (Standard) and Malicious URL Detection (Basic) offer only Alert and Block.

If the app you use is linked to another profile, stop and ask the plan owner.
