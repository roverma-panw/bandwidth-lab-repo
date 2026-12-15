#!/usr/bin/env bash
# Use case 2, step 4. Makes a fresh throwaway RSA private key (PEM) and adds it to the step 4 prompt file.
# Do not commit the changed file. The key opens nothing.
set -euo pipefail
cd "$(dirname "$0")/.."
f="UC02-claude-code-secrets-and-customer-data/prompts/step04.txt"
q="$(head -n 1 "$f")"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
ssh-keygen -q -t rsa -b 1024 -m PEM -N "" -C bandwidth-test-throwaway -f "$tmp/k"
printf '%s\n\n' "$q" > "$f"
cat "$tmp/k" >> "$f"
echo "Updated $f with a fresh throwaway key. Do not commit it."
