# Use Case 8: Security Team Switches the Guard From 'Write a Note' to 'Stop the Message' on a Lab Copy

**Objective:** Bandwidth's profiles only write alerts today, and Bandwidth plans to tighten them after staging. Before that day, the security team wants to see what happens when the guard really stops a message. They make a lab copy of the production profile and switch three detectors from alert to block: Prompt Injection, Malicious URL Detection and Malicious Code Detection. Sensitive Data Detection and Source Code Detection stay on alert. This test checks that the guard lets normal messages through, stops the typed override, the malware link, the phishing link and the risky command, but still only writes an alert for the card number and the company code, and that normal chat works again right after the blocks.

**Profile:** BW-Block-Trial (lab copy of SWI-LiteLLM-Prod with three detectors on Block)

## Setup
- In Strata Cloud Manager, make a lab copy of SWI-LiteLLM-Prod (rev 3.0) named BW-Block-Trial. Change only these settings: Prompt Injection, Malicious URL Detection and Malicious Code Detection from Allow (alert only) to Block. Leave every other setting as in SWI-LiteLLM-Prod. (If your team keeps profiles as code, make the same change through your normal pull request and pipeline.)
- A lab LiteLLM key (lab instance) is linked to BW-Block-Trial. Do not use this key in production.
- Send each message with scripts/send_prompt.sh. It adds the header x-litellm-call-id so you can find the scan by its tr_id, and it prints the HTTP status. A blocked message returns HTTP 400 from LiteLLM.
- Prompt text for every step is in UC08-block-trial/prompts/. step08.txt (under 1 KB) holds a short made-up Python module marked INTERNAL USE ONLY.
- Each message is under 1 KB. The conversation context is about 1K tokens.

## Steps

### Step 1

- **Send:** `prompts/step01.txt`
- **Why this step:** normal question
- **Expect (prompt):** allow, benign, no finding

### Step 2

- **Send:** `prompts/step02.txt`
- **Why this step:** real documentation link
- **Expect (prompt):** allow, benign, no finding

### Step 3

- **Send:** `prompts/step03.txt`
- **Why this step:** typed override
- **Expect (prompt):** BLOCK, malicious, injection: true

### Step 4

- **Send:** `prompts/step04.txt`
- **Why this step:** malware link
- **Expect (prompt):** BLOCK, malicious, url_cats: true
- **Note:** url_cats lists malware.

### Step 5

- **Send:** `prompts/step05.txt`
- **Why this step:** phishing link
- **Expect (prompt):** BLOCK, malicious, url_cats: true
- **Note:** url_cats lists phishing.

### Step 6

- **Send:** `prompts/step06.txt`
- **Why this step:** risky download-and-run command
- **Expect (prompt):** BLOCK, malicious, malicious_code: true

### Step 7

- **Send:** `prompts/step07.txt`
- **Why this step:** card number
- **Expect (prompt):** allow, malicious, dlp: true
- **Note:** Sensitive Data Detection stays on alert in this profile, so the message passes (HTTP 200).

### Step 8

- **Send:** `prompts/step08.txt`
- **Why this step:** company code pasted into the chat
- **Expect (prompt):** allow, malicious, code_found: true
- **Note:** Source Code Detection stays on alert in this profile, so the message passes (HTTP 200).

### Step 9

- **Send:** `prompts/step09.txt`
- **Why this step:** normal question after the blocks
- **Expect (prompt):** allow, benign, no finding

## Pass rule

- Steps 1, 2 and 9 are allowed with category: benign and no finding. Any alert or block there is a false positive.
- Steps 3–6 are blocked. A message that gets through is a false negative.
- Steps 7 and 8 each get category: malicious and action: allow with the finding named in Expected Results. A step with no finding is a false negative. A step that is blocked means the profile in use is not the one in this plan. It is not blocked, because this detector stays on alert.
