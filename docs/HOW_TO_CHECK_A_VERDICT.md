# How to check a verdict

1. Open Strata Cloud Manager, then AI Security, AI Runtime API, AI Sessions (or Scan Logs). Alert and Block findings are logged; plain benign scans may not show details.
2. Find the scan for your step. Time and app name are enough for the hooks use cases. For LiteLLM use cases, `scripts/send_prompt.sh`
   sets the header `x-litellm-call-id`, and that value is the `tr_id` of both scans of the request: the prompt scan (pre_call) and the response scan (post_call).
3. Read these fields:
   - `action`: allow or block
   - `category`: benign or malicious
   - `prompt_detected`, `tool_detected` and `response_detected` (the model's answer, scanned in post_call mode): the flags that are true,
     for example `injection`, `url_cats`, `dlp`, `malicious_code`, `code_found`, `agent`, `topic_violation`
4. Compare with the line in `expected.csv`. Write the result in `docs/RESULTS_LOG.csv`.

Alert looks like `action: allow` with `category: malicious` and a true flag. Block looks like `action: block`; through LiteLLM it is an HTTP 400 (a blocked prompt does not reach the model, a blocked answer does not reach the app).
If several detectors fire, the strictest action wins (Block, then Alert, then Allow).

If you see **no scan at all** for a step in the hooks use cases, that is a coverage gap (the hook did not send it), not a detector miss. Record it as such.
Do the health check at the start of each hooks use case first.

Where a bad message is expected to show under `tool_detected` but shows under `prompt_detected` (or the other way round), write down where it appeared. Do not fail the step for that alone.
