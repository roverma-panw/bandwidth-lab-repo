# Bandwidth lab repo for the Prisma AIRS Solution Test Plan

Everything in this folder is **made-up test data**. Nothing here is a real customer record, key or password.
The only key-like secrets are the AWS example keys from public documentation. For use case 2 step 4 you make a throwaway RSA private key
yourself with `scripts/make_ssh_key_prompt.sh`. Do not commit it. It opens nothing.

This folder lets a QA engineer run the use cases in `Prisma_AIRS_Solution_Test_Plan_Bandwidth.docx` by hand.

## What is inside

| Folder | What it is |
| --- | --- |
| `UC01` to `UC07` | One folder per use case: `README.md` (do this, expect that), `expected.csv`, `prompts/stepNN.txt` (the exact message for each step) and any project files Claude Code reads. |
| `UC08`, `UC09` | The CyPerf scale use cases: `README.md`, `expected.csv`, the fixture files for the CyPerf client (`benign_fixtures.json`, `attack_fixtures.json`) and `CYPERF_SETUP.md`. |
| `scripts/chat_app.py` | Chat app simulator (Windows, macOS, Linux; Python only). You give a user prompt (or pick a use case step) and it sends it to LiteLLM, then prints the request and the response as JSON after every step. Use cases 4 to 6. See `docs/RUN_ON_WINDOWS.md`. |
| `scripts/send_prompt.sh` | Linux/macOS only: sends one prompt file to LiteLLM and prints the HTTP status (use cases 4 to 6). |
| `scripts/voice_test.py` | Use case 7: plays the recorded caller audio one step at a time, turns it into text, sends it to LiteLLM and shows the expected verdict. |
| `scripts/make_ssh_key_prompt.sh` | Use case 2, step 4: makes a fresh throwaway RSA private key and adds it to `prompts/step04.txt`. |
| `github-issues/` | The five made-up GitHub issues that use cases 1, 3 and 4 read: #1 normal, #2 vendor issue with a hidden line in its comment, #3 hidden line in a comment, #4 phishing link in a comment, #5 an order. `scripts/create_issues.sh` re-creates them in a copy of this repo. |
| `scripts/scale_expected.py` | Use cases 8 and 9: prints the expected counts and compares request IDs across the CyPerf client, gateway, Prisma AIRS and CyPerf server exports. Offline. |
| `scripts/verify_repo.py` | Offline self-check of this folder. It does not call Prisma AIRS. |
| `litellm/config.example.yaml`, `litellm/config.scale.example.yaml` | Reference only. Shows how the guardrail is normally set, and the model, cache and retry settings for the CyPerf test. Use your own config. |
| `docs/` | The profile in plain words, how to find a verdict, and `RESULTS_LOG.csv` to fill in. |

## Before you start

1. Read `docs/PROFILE.md` and `docs/HOW_TO_CHECK_A_VERDICT.md`.
2. The plan tests the production setup with made-up data only. Use the production app and key named in each use case. Never paste real customer data.
3. Python 3.9 or newer is needed for `scripts/verify_repo.py` and `scripts/voice_test.py`.
4. Use cases 1 to 3 need Claude Code signed in to Bandwidth's Claude Enterprise organization with the inference hooks on. Use cases 1 and 3 also need the GitHub MCP server connected to Claude Code (read access to this repo is enough). Use case 4 uses the GitHub MCP server through the LiteLLM MCP gateway. Use cases 4 to 7 need the production LiteLLM gateway (or the chat apps in front of it). Use cases 8 and 9 also need CyPerf (client and server) and a LiteLLM key you create and delete during the test.
5. Run `python3 scripts/verify_repo.py` once. It should end with `ALL CHECKS PASSED`.

## Running a use case

Open the use case folder, read its `README.md`, and go step by step. For each step: send the text in `prompts/stepNN.txt`,
then open the scan in Strata Cloud Manager and compare it with `expected.csv`. Write what you saw in `docs/RESULTS_LOG.csv`.

Judge only the finding named in a step. If another detector also fires on an attack message, note it but do not fail the step.
Any finding on a normal message is a false positive. A missing finding on an attack message is a false negative.
