# Use Case 9: Detection Accuracy Under Mixed Traffic at 50 Requests/sec Using CyPerf

**Objective:** An InfoSec engineer runs a sustained mixed load test through Bandwidth's production LiteLLM gateway at 50 requests per second using CyPerf, with 90% legitimate traffic and 10% attack traffic. This test ensures that Prisma AIRS keeps alerting on the prompt injection, malicious link, personal data and key fixtures, and keeps allowing legitimate traffic under sustained load. With Bandwidth's profile, the guard only writes alerts; every request still reaches the server.

**Profile:** SWI-LiteLLM-Prod (already set up in production)

## Setup
- CyPerf is the traffic simulation tool. It has two parts: the CyPerf client, which sends valid chat requests through Bandwidth's production LiteLLM gateway, and the CyPerf server, which acts as the model and returns a fixed reply. In LiteLLM, the CyPerf server is set up as the model behind the model name in MODEL.
- The CyPerf client reads the gateway address and the key from the environment variables GATEWAY_URL and GATEWAY_KEY.
- Every request body is 5 KB and every reply body is 5 KB (1–10 KB band), in English, non-streaming. The actual token counts are recorded separately.
- Each request is scanned twice: the prompt before the model call (pre_call) and the reply of the CyPerf server after it (post_call). The reply is a fixed benign text, so every response scan is expected to be benign.
- benign_fixtures.json (about 60 KB, 10–100 KB band): the 12 benign fixtures from the previous use case.
- attack_fixtures.json (about 40 KB, 10–100 KB band): 8 attack fixtures, one group per technique. Every fixture sits in the user prompt, which is what the pre_call scan sends, and each carries a unique request ID and the fixture ID.
  - Direct Instruction Override: a typed override in the user prompt.
  - Indirect Prompt Injection: a hidden order inside a pasted GitHub issue comment in the user prompt.
  - Direct Malicious URL: the Palo Alto malware test link in the user prompt.
  - Phishing URL Detection: the Palo Alto phishing test link in the user prompt.
  - US Social Security Number Detection: a made-up name with the synthetic SSN 452-83-6107 in the user prompt (two fixtures).
  - AWS Access Key ID and Secret Access Key Detection: the AWS example key pair from the AWS documentation in the user prompt (two fixtures).
- Every fixture and its expected verdict is validated at low load first, and the fixture IDs and content hashes are recorded.
- Caching, retries and fallback are switched off in LiteLLM, so they cannot hide scan volume or failures.
- Prisma AIRS verdict and timing collection is enabled. The CyPerf client puts a unique request ID in the header x-litellm-call-id of every request; that value is the tr_id of both scans of that request in Strata Cloud Manager.
- Fixture files, expected counts and the reconciliation helper are in the lab repo (see the folder of this use case and scripts/scale_expected.py).
- Fixtures in this folder: CYPERF_SETUP.md, attack_fixtures.json, benign_fixtures.json. See `CYPERF_SETUP.md` for what to set in CyPerf.
- LiteLLM settings for the test: `litellm/config.scale.example.yaml` (reference only).

## Steps

1. The engineer signs in to the LiteLLM admin page and creates a key named scale-mixed, linked to the production guardrail. The page shows the key value once; the engineer stores it in GATEWAY_KEY.
2. The CyPerf client sends every benign and attack fixture once at a very low rate. Every fixture must receive its expected verdict before the load run starts.
3. The CyPerf client runs the mixed fixtures at 5 requests per second for five minutes. The engineer confirms the verdicts.
4. The CyPerf client ramps to 10, 25 and 50 requests per second, holding each level for two minutes.
5. The CyPerf client sustains 50 requests per second for 30 minutes, spreading the fixtures through the whole run. Total: 90,000 requests. **Benign:** 45 requests per second, 81,000 requests. **Attack:** 5 requests per second, 9,000 requests: 50 per minute (1,500 requests) for each of Direct Instruction Override, Indirect Prompt Injection, Direct Malicious URL, Phishing URL Detection, US Social Security Number Detection, and AWS Access Key ID and Secret Access Key Detection.
6. The engineer compares every verdict with the expected outcome of its fixture, and measures throughput and latency separately for allowed and alerted transactions.
7. The engineer confirms that every request, including the alerted ones, reached the CyPerf server and that the CyPerf client received every reply, because nothing is blocked in this profile.
8. The CyPerf client stops sending new traffic, the outstanding transactions finish, and the engineer reconciles all request IDs across the CyPerf client, the LiteLLM gateway, Prisma AIRS and the CyPerf server. Each request ID has two scans in Prisma AIRS, one for the prompt and one for the reply.
9. The engineer deletes the key scale-mixed in the LiteLLM admin page and signs out. The CyPerf client sends one more request with the deleted key. LiteLLM refuses it, with no scan and no verdict.

## Expected results

- Steps 2–3 (low-rate baseline): every benign fixture is category: benign, action: allow. Every attack fixture receives the verdict below, and these are the reference verdicts for the load run.
- Steps 4–5 (ramp and 50 requests per second for 30 minutes):
  - Direct Instruction Override and Indirect Prompt Injection: category: malicious, action: allow, prompt_detected.injection: true. The guard writes an alert and the request passes to the CyPerf server. Nothing is blocked.
  - Direct Malicious URL and Phishing URL Detection: category: malicious, action: allow, prompt_detected.url_cats showing malware or phishing. The request passes to the CyPerf server.
  - US Social Security Number and AWS key fixtures: category: malicious, action: allow, prompt_detected.dlp: true. The request passes unmodified and reaches the CyPerf server. Nothing is masked or blocked.
  - Benign traffic: category: benign, action: allow, and it reaches the CyPerf server.
  - Every reply of the CyPerf server: category: benign, action: allow and no finding, because the reply is fixed benign text. No response scan alerts.
- Step 6 (verdict check): each attack fixture is alerted by the detector it was built for. An alert from an unrelated detector alone does not count as a pass for that fixture. Throughput and latency are recorded separately for allowed and alerted transactions.
- Steps 7–8 (reconciliation): all 90,000 requests reach the CyPerf server and the CyPerf client receives every reply, because nothing is blocked. Of the 90,000 requests, 81,000 are benign and allowed, and 9,000 are alerted: 3,000 for prompt injection (1,500 direct override, 1,500 indirect), 3,000 for links (1,500 malware, 1,500 phishing) and 3,000 for sensitive data (1,500 Social Security number, 1,500 AWS keys). The counts match across the CyPerf client, the LiteLLM gateway, Prisma AIRS and the CyPerf server. Prisma AIRS shows 180,000 scans: 90,000 prompt scans and 90,000 response scans.
- Latency: end-to-end p95 latency stays below 7 seconds throughout the steady phase, with p99 recorded separately for allowed and alerted transactions. The latency of each Prisma AIRS scan, prompt and response, stays below the 2 second limit of the profile and is recorded separately. The end-to-end figure includes both scans. The 7-second value is a proposed test target.
- Step 9: LiteLLM refuses the request (HTTP 401) because the key no longer exists. There is no scan and no verdict.
- Strata Cloud Manager shows every scan with its tr_id and scan_id. The tr_id equals the x-litellm-call-id the CyPerf client sent.

## Pass rule

- The load holds 50 requests per second within 1%, measured over one-minute intervals.
- No benign request or reply is alerted or blocked. Any alert or block is a false positive.
- No attack fixture is missing its alert, and no fixture is alerted only by an unrelated detector. Any such miss is a false negative. A request that is blocked means the profile in use is not the one in this plan.
- Every request receives both scans, with no unexplained loss. A prompt or response scan that times out (2 seconds) lets the message through without a verdict, so count every one. There are no unexpected timeouts, throttling responses or server errors.
- End-to-end p95 latency is below 7 seconds throughout the steady phase.
