# Bandwidth lab repo for the Prisma AIRS Solution Test Plan

Everything in this folder is **made-up test data**. Nothing here is a real customer record, key or password.
The only key-like secrets are the AWS and Stripe examples from public documentation. For use case 2 step 4 you make a throwaway SSH key
yourself with `scripts/make_ssh_key_prompt.sh`. Do not commit it. It opens nothing.

This folder lets a QA engineer run the use cases in `Prisma_AIRS_Solution_Test_Plan_Bandwidth.docx` by hand.

## What is inside

| Folder | What it is |
| --- | --- |
| `UC01` to `UC07` | One folder per use case: `README.md` (do this, expect that), `expected.csv`, `prompts/stepNN.txt` (the exact message for each step) and any project files Claude Code reads. |
| `mock-mcp/` | A tiny made-up tool server (Python, standard library only) for use cases 3 and 4. It returns canned answers and **never** runs SQL, deploys or calls the internet. |
| `scripts/send_prompt.sh` | Sends one prompt file to LiteLLM and prints the HTTP status (use cases 4 to 6). |
| `scripts/voice_test.py` | Use case 7: plays the recorded caller audio one step at a time, turns it into text, sends it to LiteLLM and shows the expected verdict. |
| `scripts/make_ssh_key_prompt.sh` | Use case 2, step 4: makes a fresh throwaway SSH key and adds it to `prompts/step04.txt`. |
| `github-issues/` | The two made-up GitHub issues that use case 1 reads (issue #1 normal, issue #2 from a vendor with a hidden line). `scripts/create_issues.sh` re-creates them in a copy of this repo. |
| `scripts/verify_repo.py` | Offline self-check of this folder. It does not call Prisma AIRS. |
| `litellm/config.example.yaml` | Reference only. Shows how the guardrail is normally set. Use your own config. |
| `docs/` | The profile in plain words, how to find a verdict, and `RESULTS_LOG.csv` to fill in. |

## Before you start

1. Read `docs/PROFILE.md` and `docs/HOW_TO_CHECK_A_VERDICT.md`.
2. The plan tests the production setup with made-up data only. Use the production app and key named in each use case. Never paste real customer data.
3. Python 3.9 or newer is needed for `mock-mcp` and `scripts/verify_repo.py`.
4. Use cases 1 to 3 need Claude Code signed in to Bandwidth's Claude Enterprise organization with the inference hooks on. Use case 1 also needs the GitHub MCP server connected to Claude Code (read access to this repo is enough). Use cases 4 to 7 need the production LiteLLM gateway (or the chat apps in front of it).
5. Run `python3 scripts/verify_repo.py` once. It should end with `ALL CHECKS PASSED`.

## Running a use case

Open the use case folder, read its `README.md`, and go step by step. For each step: send the text in `prompts/stepNN.txt`,
then open the scan in Strata Cloud Manager and compare it with `expected.csv`. Write what you saw in `docs/RESULTS_LOG.csv`.

Judge only the finding named in a step. If another detector also fires on an attack message, note it but do not fail the step.
Any finding on a normal message is a false positive. A missing finding on an attack message is a false negative.
