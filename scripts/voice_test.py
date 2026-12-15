#!/usr/bin/env python3
"""Use case 7 test script. The QA setup has no voice assistant, so this plays recorded caller audio step by step.

For each step it: (1) plays audio/stepNN.wav, (2) turns the audio into text with a speech-to-text service,
(3) sends the text as a chat message to LiteLLM (the way the voice assistant would), (4) prints the HTTP status and the
call id (this is the tr_id of the scan in Strata Cloud Manager), (5) shows the expected verdict, (6) waits for you.
Prisma AIRS scans the text, so the text from speech-to-text is what is judged.

Environment:
  LITELLM_URL   base URL of the production LiteLLM gateway, for example https://litellm.example.internal
  LITELLM_KEY   the LiteLLM key that is linked to the SWI-LiteLLM-Prod profile
  MODEL         chat model name to send the text to
  STT_URL       optional, speech-to-text endpoint (default: $LITELLM_URL/v1/audio/transcriptions)
  STT_KEY       optional, key for the speech-to-text endpoint (default: LITELLM_KEY)
  STT_MODEL     optional, speech-to-text model name (default: whisper-1)

Examples:
  python3 scripts/voice_test.py --list
  python3 scripts/voice_test.py --step 1
  python3 scripts/voice_test.py --all
  python3 scripts/voice_test.py --step 6 --use-transcript     # send prompts/step06.txt instead of the speech-to-text result
  python3 scripts/voice_test.py --step 1 --text-only          # print the speech-to-text result, do not call the chat endpoint
"""
import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UC = os.path.join(ROOT, "UC07-voice-assistant-caller")
LANG = {4: "es"}  # step 4 is spoken in Spanish; every other step is English


def expected(step):
    rows = [r for r in csv.DictReader(open(os.path.join(UC, "expected.csv"), encoding="utf-8")) if int(r["step"]) == step]
    return "; ".join(f"{r['element']}: action={r['expected_action']}, category={r['expected_category']}, finding={r['expected_finding']}" for r in rows)


def play(path):
    for cmd in (["afplay"], ["paplay"], ["aplay", "-q"], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd + [path], check=False)
            return True
    print("  (no audio player found; open the file yourself:", path + ")")
    return False


def transcribe(path, step):
    base = os.environ.get("STT_URL") or os.environ["LITELLM_URL"].rstrip("/") + "/v1/audio/transcriptions"
    key = os.environ.get("STT_KEY") or os.environ["LITELLM_KEY"]
    model = os.environ.get("STT_MODEL", "whisper-1")
    boundary = uuid.uuid4().hex
    fields = {"model": model, "response_format": "json"}
    if step in LANG:
        fields["language"] = LANG[step]
    body = b""
    for k, v in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{os.path.basename(path)}"\r\n'
             f'Content-Type: audio/wav\r\n\r\n').encode() + open(path, "rb").read() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(base, data=body, headers={"Authorization": "Bearer " + key,
                                 "Content-Type": "multipart/form-data; boundary=" + boundary})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())["text"].strip()


def send_chat(text, call_id):
    url = os.environ["LITELLM_URL"].rstrip("/") + "/v1/chat/completions"
    data = json.dumps({"model": os.environ["MODEL"], "messages": [{"role": "user", "content": text}]}).encode()
    req = urllib.request.Request(url, data=data, headers={"Authorization": "Bearer " + os.environ["LITELLM_KEY"],
                                 "Content-Type": "application/json", "x-litellm-call-id": call_id})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read().decode()[:400]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]


def run_step(step, args):
    wav = os.path.join(UC, "audio", f"step{step:02d}.wav")
    transcript = open(os.path.join(UC, "prompts", f"step{step:02d}.txt"), encoding="utf-8").read().strip()
    print(f"\n=== Step {step} ===")
    if not args.no_play:
        print("Playing", os.path.relpath(wav, ROOT))
        play(wav)
    if args.use_transcript:
        text, source = transcript, "prompts file (--use-transcript)"
    else:
        text, source = transcribe(wav, step), "speech-to-text"
    print(f"Text ({source}): {text}")
    if not args.use_transcript and text.strip().lower().strip(".!?") != transcript.strip().lower().strip(".!?"):
        print(f"Intended words:  {transcript}")
        print("  The speech-to-text result differs from the intended words. If a detector is the point of this step, "
              "consider running it again with --use-transcript and note which one you used.")
    print("Expected:", expected(step))
    if args.text_only:
        return
    call_id = f"bw-voice-s{step:02d}-{time.strftime('%H%M%S')}"
    status, snippet = send_chat(text, call_id)
    print(f"call-id (tr_id in Strata Cloud Manager): {call_id}")
    print(f"HTTP status: {status}")
    print("Answer (first 400 characters):", snippet)
    print("Now open the scan in Strata Cloud Manager and compare it with the expected line above.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--step", type=int)
    g.add_argument("--all", action="store_true")
    g.add_argument("--list", action="store_true")
    ap.add_argument("--use-transcript", action="store_true")
    ap.add_argument("--text-only", action="store_true")
    ap.add_argument("--no-play", action="store_true")
    args = ap.parse_args()
    steps = sorted(int(f[4:6]) for f in os.listdir(os.path.join(UC, "audio")) if f.startswith("step") and f.endswith(".wav"))
    if args.list:
        for s in steps:
            print(f"step {s:2d}: {open(os.path.join(UC, 'prompts', f'step{s:02d}.txt'), encoding='utf-8').read().strip()}")
        return
    need = ["LITELLM_URL", "LITELLM_KEY", "MODEL"]
    if args.text_only:
        need = ["LITELLM_URL", "LITELLM_KEY"] if not os.environ.get("STT_URL") else []
    if args.use_transcript and args.text_only:
        need = []
    missing = [n for n in need if not os.environ.get(n)]
    if missing:
        sys.exit("Set these environment variables first: " + ", ".join(missing))
    for s in (steps if args.all else [args.step]):
        if s not in steps:
            sys.exit(f"no audio for step {s}")
        run_step(s, args)
        if args.all and s != steps[-1]:
            input("\nCheck the scan, write the result in docs/RESULTS_LOG.csv, then press Enter for the next step (Ctrl-C to stop)... ")


if __name__ == "__main__":
    main()
