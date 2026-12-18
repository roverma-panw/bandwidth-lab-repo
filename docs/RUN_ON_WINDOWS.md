# Run a use case on a Windows VM (PowerShell)

Use cases 4, 5 and 6 are chat conversations. `scripts\chat_app.py` plays the chat app: it sends one user prompt to the LiteLLM gateway,
prints the request and the response as JSON, and keeps the conversation going like a chatbot.

## 1. Get the repo and check Python
```powershell
cd $HOME\Downloads
git clone https://github.com/roverma-panw/bandwidth-lab-repo
cd bandwidth-lab-repo
py --version        # Python 3.9 or newer; if `py` is missing use `python`
```
If Python is not installed, you do not need an installer. Download the embeddable zip from
https://www.python.org/ftp/python/3.12.8/python-3.12.8-embed-amd64.zip, unzip it to `$HOME\\Downloads\\python-embed`, and use
`$HOME\\Downloads\\python-embed\\python.exe` instead of `py` in the commands below (the script uses only the standard library).

## 2. Point the script at LiteLLM (PowerShell uses `$env:`, not `export`)
```powershell
$env:LITELLM_URL = "http://<your-litellm-host>"
$KeyFile = "C:\path\to\your_litellm_key.txt"      # a file that holds the key; the script never prints it
py scripts\chat_app.py --list-models --key-file $KeyFile      # shows the model names; copy the AWS Bedrock one
$env:MODEL = "<model name>"                         # not needed when LiteLLM offers only one model
```

## 3. Run use case 4
```powershell
py scripts\chat_app.py --key-file $KeyFile --uc UC04 --step 1          # one step
py scripts\chat_app.py --key-file $KeyFile --uc UC04 --all --pause     # every step in order; press Enter between steps
py scripts\chat_app.py --key-file $KeyFile --uc UC04 --all --log uc04_log.jsonl
```
Your own prompt instead of a file: `py scripts\chat_app.py --key-file $KeyFile --prompt "Hi, where is my order BW-48213?"`,
or start the chat and type prompts one after another: `py scripts\chat_app.py --key-file $KeyFile` (commands: /reset, /history, /quit).

After every step the script prints the request (key hidden), the HTTP status and the full response JSON, then the assistant's answer.
`call-id / tr_id` is the id to search in Strata Cloud Manager (AI Security > AI Runtime API > AI Sessions). The prompt scan and the answer scan share it.
Compare the scan with the rows of `UC04-order-helper-bot\expected.csv`, then write the result in `docs\RESULTS_LOG.csv`.

Use cases 5 and 6 work the same way (`--uc UC05`, `--uc UC06`). For UC06 step 3, 4 and 8 the prompt files already hold the full text.
Use case 7 uses `scripts\voice_test.py`. Use cases 8 and 9 use CyPerf (see `UC08-cyperf-sustained-benign\CYPERF_SETUP.md`).
