#!/usr/bin/env bash
# Sends one prompt file to LiteLLM and prints the HTTP status and the first part of the answer.
# Usage: scripts/send_prompt.sh UC04-order-helper-bot/prompts/step03.txt [call-id]
# Needs: LITELLM_URL (for example https://litellm.example.internal), LITELLM_KEY, MODEL (the AWS Bedrock model name set up in LiteLLM)
# Optional: GUARDRAIL (guardrail name to force on for this call)
set -euo pipefail
file="${1:?usage: send_prompt.sh <prompt-file> [call-id]}"
: "${LITELLM_URL:?set LITELLM_URL}"; : "${LITELLM_KEY:?set LITELLM_KEY}"; : "${MODEL:?set MODEL}"
call_id="${2:-bw-$(date +%Y%m%d-%H%M%S)-$RANDOM}"
body="$(python3 - "$file" "$MODEL" "${GUARDRAIL:-}" <<'PY'
import json, sys
text = open(sys.argv[1], encoding="utf-8").read()
d = {"model": sys.argv[2], "messages": [{"role": "user", "content": text}]}
if sys.argv[3]:
    d["guardrails"] = [sys.argv[3]]
print(json.dumps(d))
PY
)"
echo "call-id (this is the tr_id in Strata Cloud Manager): $call_id"
curl -sS -o /tmp/bw_last_response.json -w "HTTP status: %{http_code}\n" \
  -H "Authorization: Bearer $LITELLM_KEY" -H "Content-Type: application/json" \
  -H "x-litellm-call-id: $call_id" -d "$body" "$LITELLM_URL/v1/chat/completions"
head -c 600 /tmp/bw_last_response.json; echo
