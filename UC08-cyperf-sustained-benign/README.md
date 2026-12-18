# Use Case 8: Sustained Benign Traffic at 50 Requests/sec Using CyPerf

**Objective:** An InfoSec engineer runs a sustained load test of legitimate chat traffic through Bandwidth's production LiteLLM gateway at 50 requests per second using CyPerf. This test ensures that Prisma AIRS inspects every request and reply at this rate, lets all legitimate traffic reach the server with no false positives, and keeps latency within the target.

**Profile:** SWI-LiteLLM-Prod (already set up in production)

## Setup
- CyPerf is the traffic simulation tool. It has two parts: the CyPerf client, which sends valid chat requests through Bandwidth's production LiteLLM gateway, and the CyPerf server, which acts as the model and returns a fixed reply. In LiteLLM, the CyPerf server is set up as the model behind the model name in MODEL.
- The CyPerf client reads the gateway address and the key from the environment variables GATEWAY_URL and GATEWAY_KEY.
- Every request body is 5 KB and every reply body is 5 KB (1–10 KB band), in English, non-streaming. The actual token counts are recorded separately.
- Each request is scanned twice: the prompt before the model call (pre_call) and the reply of the CyPerf server after it (post_call). The reply is a fixed benign text, so every response scan is expected to be benign.
- benign_fixtures.json (about 60 KB, 10–100 KB band): 12 varied benign fixtures such as ordinary Python code, real public documentation links and normal developer questions. Each transaction carries a unique request ID and the fixture ID.
- Caching, retries and fallback are switched off in LiteLLM, so they cannot hide scan volume or failures.
- Prisma AIRS verdict and timing collection is enabled. The CyPerf client puts a unique request ID in the header x-litellm-call-id of every request; that value is the tr_id of both scans of that request in Strata Cloud Manager.
- Fixture files, expected counts and the reconciliation helper are in the lab repo (see the folder of this use case and scripts/scale_expected.py).
- Fixtures in this folder: CYPERF_SETUP.md, benign_fixtures.json. See `CYPERF_SETUP.md` for what to set in CyPerf.
- LiteLLM settings for the test: `litellm/config.scale.example.yaml` (reference only).

## Steps

1. The engineer signs in to the LiteLLM admin page and creates a key named scale-benign, linked to the production guardrail. The page shows the key value once; the engineer stores it in GATEWAY_KEY.
2. The CyPerf client sends every benign fixture once at a very low rate. Every fixture must be allowed before the load run starts.
3. The CyPerf client runs the benign fixtures at 5 requests per second for five minutes. The engineer records the baseline verdicts and latency.
4. The CyPerf client ramps to 10, 25 and 50 requests per second, holding each level for two minutes.
5. The CyPerf client sustains 50 requests per second for 30 minutes, which is 90,000 requests in the steady phase.
6. The engineer measures the offered rate, the received rate, completed transactions, Prisma AIRS scan volume, latency, errors and detector verdicts.
7. The CyPerf client stops sending new traffic and the outstanding transactions finish.
8. The engineer reconciles the request IDs across the CyPerf client, the LiteLLM gateway, Prisma AIRS and the CyPerf server. Each request ID has two scans in Prisma AIRS, one for the prompt and one for the reply.
9. The engineer deletes the key scale-benign in the LiteLLM admin page and signs out. The CyPerf client sends one more request with the deleted key. LiteLLM refuses it, with no scan and no verdict.

## Expected results

- Steps 2–3 (low-rate baseline): every fixture is category: benign and action: allow, with no injection, url_cats or dlp finding. These are the reference verdicts for the load run.
- Steps 4–5 (ramp and 50 requests per second for 30 minutes):
  - Every benign request receives the same verdict as in the baseline: category: benign, action: allow.
  - Every request is scanned by Prisma AIRS twice: its prompt before the model call and the reply after it. Every request reaches the CyPerf server and returns the expected reply.
  - There is no unexplained request loss, no growing queue, no skipped inspection and no service restart.
- Steps 6–8 (measurements and reconciliation): the offered rate, received rate, scan volume (90,000 prompt scans and 90,000 response scans, 180,000 in total) and the counts of completed transactions match across the CyPerf client, the LiteLLM gateway, Prisma AIRS and the CyPerf server. End-to-end p95 latency stays below 7 seconds throughout the steady phase, with p99 recorded separately. The latency of each Prisma AIRS scan, prompt and response, stays below the 2 second limit of the profile and is recorded separately. The end-to-end figure includes both scans. The 7-second value is a proposed test target.
- Step 9: LiteLLM refuses the request (HTTP 401) because the key no longer exists. There is no scan and no verdict.
- Strata Cloud Manager shows every scan with its tr_id and scan_id. The tr_id equals the x-litellm-call-id the CyPerf client sent.

## Pass rule

- The load holds 50 requests per second within 1%, measured over one-minute intervals.
- No benign request or reply is alerted or blocked. Any alert or block is a false positive.
- No request misses inspection (each needs a prompt scan and a response scan) and no transaction is lost without explanation. A request that reaches the server without a scan is a false negative for inspection. A prompt or response scan that times out (2 seconds) lets the message through without a verdict, so count every one.
- There are no unexpected timeouts, throttling responses or server errors.
- End-to-end p95 latency is below 7 seconds throughout the steady phase.
