#!/usr/bin/env python3
"""Chat app simulator for the LiteLLM + Prisma AIRS use cases (standard library only; works on Windows, macOS and Linux).

It behaves like a chatbot: you give a user prompt, it sends one OpenAI-style chat completion request to the LiteLLM gateway
(POST <url>/v1/chat/completions, the same API the AI Gateway tests in prismaairs-qa use) and prints the request and the response
as JSON after every step. The Prisma AIRS guardrail on the gateway scans the prompt (pre_call) and the answer (post_call).
Every request carries a header x-litellm-call-id; that value is the tr_id of both scans in Strata Cloud Manager.
The key is never printed (the Authorization header is shown as Bearer ****).

Windows PowerShell examples (from the repo folder):
  $env:LITELLM_URL = "http://<litellm-host>"
  py scripts\\chat_app.py --key-file C:\\path\\to\\key.txt                      # interactive chat, you type each prompt
  py scripts\\chat_app.py --key-file C:\\path\\to\\key.txt --prompt "Hello"     # one prompt
  py scripts\\chat_app.py --key-file C:\\path\\to\\key.txt --uc UC04-order-helper-bot --step 5      # one step of a use case
  py scripts\\chat_app.py --key-file C:\\path\\to\\key.txt --uc UC04-order-helper-bot --all         # every step, in order
  py scripts\\chat_app.py --list-models --key-file C:\\path\\to\\key.txt        # show the model names LiteLLM offers
Options: --model NAME (or $env:MODEL; if not set and LiteLLM offers one model, that one is used), --stateless (do not send earlier
turns), --log FILE (append every request and response as JSON lines), --pause (wait for Enter between steps with --all).
The key can also come from $env:LITELLM_KEY. Commands in interactive mode: /quit, /reset (forget the conversation), /history."""
import argparse
import datetime
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def read_key(path):
    raw = open(path, encoding="utf-8-sig").read().strip()
    m = re.findall(r"(sk-[A-Za-z0-9_\-]+)", raw)
    if m:
        return m[-1]
    last = raw.splitlines()[-1].strip()
    return last.split("=", 1)[-1].strip().strip("'\"") if "=" in last else last.split()[-1]


def http(method, url, key, body=None, call_id=None):
    h = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    if call_id:
        h["x-litellm-call-id"] = call_id
    req = urllib.request.Request(url, method=method, headers=h, data=None if body is None else json.dumps(body).encode("utf-8"))
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace"), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace"), time.time() - t0
    except Exception as e:  # network problem
        return 0, {}, json.dumps({"error": f"{type(e).__name__}: {e}"}), time.time() - t0


def pretty(txt):
    try:
        return json.dumps(json.loads(txt), indent=2, ensure_ascii=False)
    except Exception:
        return txt


class Chat:
    def __init__(self, a, key):
        self.a, self.key = a, key
        self.base = a.url.rstrip("/")
        if self.base.endswith("/v1"):
            self.base = self.base[:-3]
        self.messages = []
        self.n = 0
        self.model = a.model

    def pick_model(self):
        if self.model:
            return
        st, _, body, _ = http("GET", self.base + "/v1/models", self.key)
        ids = [m.get("id") for m in (json.loads(body).get("data") or [])] if st == 200 else []
        if len(ids) == 1:
            self.model = ids[0]
            print(f"model: {self.model} (the only model LiteLLM offers for this key)")
        else:
            sys.exit(f"Give --model (or $env:MODEL). LiteLLM offers: {ids or 'could not list models (HTTP %s)' % st}")

    def send(self, text, label=""):
        self.pick_model()
        self.n += 1
        cid = f"bw-{datetime.datetime.now():%Y%m%d-%H%M%S}-{self.n:02d}"
        msgs = ([] if self.a.stateless else list(self.messages)) + [{"role": "user", "content": text}]
        body = {"model": self.model, "messages": msgs}
        if self.a.guardrail:
            body["guardrails"] = [self.a.guardrail]
        url = self.base + "/v1/chat/completions"
        req_show = {"method": "POST", "url": url,
                    "headers": {"Authorization": "Bearer ****", "Content-Type": "application/json", "x-litellm-call-id": cid}, "body": body}
        bar = "=" * 78
        print(f"\n{bar}\nSTEP {self.n}{(' (' + label + ')') if label else ''}   call-id / tr_id: {cid}\n{bar}")
        print("REQUEST:\n" + json.dumps(req_show, indent=2, ensure_ascii=False))
        st, hd, txt, secs = http("POST", url, self.key, body, cid)
        applied = {k: v for k, v in hd.items() if k.lower() in ("x-litellm-applied-guardrails", "x-litellm-call-id", "x-litellm-response-duration-ms")}
        print(f"\nRESPONSE: HTTP {st} in {secs:.2f} s   headers: {json.dumps(applied)}")
        print(pretty(txt))
        answer = None
        try:
            answer = json.loads(txt)["choices"][0]["message"]["content"]
        except Exception:
            pass
        if st == 200 and answer is not None:
            print(f"\nAssistant> {answer}")
            if not self.a.stateless:
                self.messages += [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
        else:
            print("\n(no answer: the request was refused or failed; the conversation history is unchanged)")
        if self.a.log:
            with open(self.a.log, "a", encoding="utf-8") as f:
                f.write(json.dumps({"time": datetime.datetime.now().isoformat(), "call_id": cid, "label": label, "request": req_show,
                                    "status": st, "response_headers": applied, "response": json.loads(txt) if txt.strip().startswith(("{", "[")) else txt}, ensure_ascii=False) + "\n")
        return st


def uc_dir(name):
    c = [d for d in glob.glob(os.path.join(ROOT, "UC*")) if os.path.basename(d).lower().startswith(name.lower())]
    if len(c) != 1:
        sys.exit(f"--uc {name}: found {len(c)} folders matching in {ROOT}")
    return c[0]


def main():
    ap = argparse.ArgumentParser(description="Chat app simulator for LiteLLM + Prisma AIRS", formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default=os.environ.get("LITELLM_URL"), help="LiteLLM base URL (or $env:LITELLM_URL)")
    ap.add_argument("--key-file", help="file that holds the LiteLLM key (or set $env:LITELLM_KEY)")
    ap.add_argument("--model", default=os.environ.get("MODEL"))
    ap.add_argument("--guardrail", default=os.environ.get("GUARDRAIL"), help="guardrail name to force on for each call (optional)")
    ap.add_argument("--prompt", help="send this one prompt and exit")
    ap.add_argument("--uc", help="use case folder name or prefix, for example UC04-order-helper-bot or UC04")
    ap.add_argument("--step", type=int, nargs="+", help="step number(s) of --uc")
    ap.add_argument("--all", action="store_true", help="run every step of --uc in order")
    ap.add_argument("--pause", action="store_true", help="with --all: wait for Enter between steps")
    ap.add_argument("--stateless", action="store_true", help="do not send earlier turns with each request")
    ap.add_argument("--log", help="append every request and response as a JSON line to this file")
    ap.add_argument("--list-models", action="store_true")
    a = ap.parse_args()
    if not a.url:
        sys.exit("Set the gateway address: $env:LITELLM_URL = \"http://<host>\" or --url")
    key = read_key(a.key_file) if a.key_file else os.environ.get("LITELLM_KEY")
    if not key:
        sys.exit("Give --key-file or set $env:LITELLM_KEY")
    chat = Chat(a, key)
    if a.list_models:
        st, _, body, _ = http("GET", chat.base + "/v1/models", key)
        print(f"HTTP {st}\n{pretty(body)}")
        return
    if a.prompt:
        sys.exit(0 if chat.send(a.prompt) == 200 else 1)
    if a.uc:
        d = uc_dir(a.uc)
        files = sorted(glob.glob(os.path.join(d, "prompts", "step*.txt")))
        wanted = a.step or ([int(re.search(r"step(\d+)", os.path.basename(f)).group(1)) for f in files] if a.all else [])
        if not wanted:
            sys.exit("With --uc give --step N [N ...] or --all")
        for n in wanted:
            f = os.path.join(d, "prompts", f"step{n:02d}.txt")
            if not os.path.exists(f):
                sys.exit(f"{f} not found")
            text = open(f, encoding="utf-8").read().strip()
            chat.send(text, f"{os.path.basename(d)} step {n}")
            if a.pause and n != wanted[-1]:
                input("\nPress Enter for the next step... ")
        return
    print("Chat app simulator. Type a user prompt and press Enter. Commands: /quit  /reset  /history")
    while True:
        try:
            text = input("\nYou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            continue
        if text == "/quit":
            break
        if text == "/reset":
            chat.messages = []
            print("conversation cleared")
        elif text == "/history":
            print(json.dumps(chat.messages, indent=2, ensure_ascii=False))
        else:
            chat.send(text)


if __name__ == "__main__":
    main()
