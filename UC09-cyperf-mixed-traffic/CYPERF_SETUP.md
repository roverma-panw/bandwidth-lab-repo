# CyPerf scale test (use cases 8 and 9)

Topology: **CyPerf client -> LiteLLM gateway (with the Prisma AIRS guardrail in pre_call and post_call mode) -> CyPerf server (acts as the model)**.

## Files
| File | What it is |
| --- | --- |
| `benign_fixtures.json` | 12 benign fixtures, about 5 KB each. Used by use case 8 and 9. |
| `attack_fixtures.json` (use case 9 only) | 8 attack fixtures: 1 direct override, 1 indirect injection, 1 malware link, 1 phishing link, 2 Social Security number, 2 AWS key. Also lists the load mix per minute. |

Every fixture has `fixture_id`, the message to send, the expected verdict and a `sha256` of the message. Record the hashes before the run
and check them again after, so you know the fixtures were not changed.

## What to set in CyPerf (names differ by CyPerf version; map them to your version)
- Client: HTTP POST to `GATEWAY_URL/v1/chat/completions`, header `Authorization: Bearer $GATEWAY_KEY`, JSON body with `model` set to the model name of the CyPerf server in LiteLLM (`cyperf-model` in `litellm/config.scale.example.yaml`), `stream: false`.
- Body: take `messages` from one fixture, chosen at random by the weights below. Do not change the message text.
- Header `x-litellm-call-id`: a unique request ID per request (for example a UUID). This is the `tr_id` in Strata Cloud Manager.
- Server: answer every request with HTTP 200 and a fixed benign reply of about 5 KB in the OpenAI chat response format.
- Load profile: 5 minutes at 5 requests per second, then 2 minutes each at 10, 25 and 50 requests per second, then 30 minutes at 50 requests per second (90,000 requests).
- Use case 8 mix: all 12 benign fixtures. Use case 9 mix per minute: benign 2,700, then 50 each of override, indirect injection, malware link, phishing link, Social Security number (two fixtures) and AWS key (two fixtures).
- Set the environment variables `GATEWAY_URL` and `GATEWAY_KEY` for the client. Create the key in the LiteLLM admin page, keep it out of the repo, delete it at step 9.

## Expected counts and reconciliation
`python3 scripts/scale_expected.py` prints the expected counts. `python3 scripts/scale_expected.py --reconcile client.csv gateway.csv airs.csv server.csv`
compares request IDs across the four places (each CSV needs a `request_id` column).

Alert-only profile: nothing is blocked, so every one of the 90,000 requests reaches the CyPerf server. Prisma AIRS shows 180,000 scans (a prompt scan and a response scan per request, same tr_id). The replies are fixed benign text, so no response scan alerts. In use case 9, 9,000 of them are alerted.
