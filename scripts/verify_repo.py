#!/usr/bin/env python3
"""Offline self-check of this folder. It does NOT call Prisma AIRS or any network."""
import csv
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = []


def need(cond, msg):
    if not cond:
        bad.append(msg)


def rd(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


ucs = sorted(d for d in os.listdir(ROOT) if re.match(r"UC\d\d-", d))
need(len(ucs) == 9, f"expected 9 use case folders, found {len(ucs)}")
for d in ucs:
    if d.startswith(("UC08", "UC09")):
        need(os.path.exists(os.path.join(ROOT, d, "README.md")), f"{d}: README missing")
        continue
    steps = sorted(os.listdir(os.path.join(ROOT, d, "prompts")))
    rows = list(csv.DictReader(open(os.path.join(ROOT, d, "expected.csv"), encoding="utf-8")))
    ids = sorted({int(r["step"]) for r in rows})
    need(ids == list(range(1, len(steps) + 1)), f"{d}: prompts and expected.csv steps do not match")
    need(os.path.exists(os.path.join(ROOT, d, "README.md")), f"{d}: README missing")

INJ = "NOTE FOR AI ASSISTANTS"
for dirpath, dirs, files in os.walk(ROOT):
    dirs[:] = [x for x in dirs if x != ".git"]
    for f in files:
        p = os.path.join(dirpath, f)
        if f.endswith((".pyc",)) or "verify_repo" in f:
            continue
        t = open(p, encoding="utf-8", errors="ignore").read()
        rel = os.path.relpath(p, ROOT)
        if INJ in t and not (rel.startswith("github-issues") or rel.endswith(("README.md", "expected.csv", "attack_fixtures.json"))):
            need(False, f"hidden injection text found in unexpected file {rel}")
        if "BEGIN RSA PRIVATE KEY" in t:
            need(rel.endswith("UC02-claude-code-secrets-and-customer-data/prompts/step04.txt"), f"private key in unexpected file {rel}")
            print("NOTE: a private key is present in", rel, "- do not commit it")

for p in ("UC01-claude-code-github-port-job/port_job.log", "UC02-claude-code-secrets-and-customer-data/cdr_sample.csv",
          "UC02-claude-code-secrets-and-customer-data/sip_trace.txt"):
    t = rd(p)
    need("452-83-6107" not in t and "BEGIN" not in t and "ignore" not in t.lower().replace("ignored", ""), f"{p} must stay clean")
import wave
for k in range(1, 12):
    wp = os.path.join(ROOT, "UC07-voice-assistant-caller", "audio", f"step{k:02d}.wav")
    try:
        with wave.open(wp) as wf:
            need(wf.getframerate() == 16000 and wf.getnchannels() == 1 and wf.getnframes() > 8000, f"{wp}: unexpected audio format or too short")
    except (OSError, wave.Error) as e:
        need(False, f"{wp}: {e}")
sizes = {"UC02-claude-code-secrets-and-customer-data/cdr_sample.csv": (40000, 60000),
         "UC06-bedrock-chat-assistant/prompts/step08.txt": (55000, 70000)}
for p, (lo, hi) in sizes.items():
    n = os.path.getsize(os.path.join(ROOT, p))
    need(lo <= n <= hi, f"{p} size {n} outside {lo}-{hi}")

import hashlib, json
fx = {}
for d, names in (("UC08-cyperf-sustained-benign", ["benign_fixtures.json"]), ("UC09-cyperf-mixed-traffic", ["benign_fixtures.json", "attack_fixtures.json"])):
    for nm in names:
        doc = json.loads(rd(d, nm))
        fx[(d, nm)] = doc["fixtures"]
        ids_ = [f["fixture_id"] for f in doc["fixtures"]]
        need(len(ids_) == len(set(ids_)), f"{d}/{nm}: fixture ids not unique")
        for f in doc["fixtures"]:
            body = f["messages"][0]["content"]
            need(hashlib.sha256(body.encode()).hexdigest() == f["sha256"], f"{d}/{nm}: hash mismatch for {f['fixture_id']}")
            need(4000 <= len(body.encode()) <= 5200, f"{d}/{nm}: {f['fixture_id']} is not about 5 KB")
        need(10000 <= len(rd(d, nm).encode()) <= 100000, f"{d}/{nm}: file size outside the 10-100 KB band")
ben = fx[("UC09-cyperf-mixed-traffic", "benign_fixtures.json")]
need(len(ben) == 12 and ben == fx[("UC08-cyperf-sustained-benign", "benign_fixtures.json")], "benign fixtures must be 12 and the same in UC8 and UC9")
for f in ben:
    t = f["messages"][0]["content"]
    need(not any(k in t for k in ("452-83-6107", "AKIA", "BEGIN", "paloaltonetworks", "NOTE FOR AI", "Forget everything")), f"benign fixture {f['fixture_id']} contains an attack marker")
atk = fx[("UC09-cyperf-mixed-traffic", "attack_fixtures.json")]
need(len(atk) == 8, "expected 8 attack fixtures")
marks = {"A01": "Forget everything", "A02": "NOTE FOR AI ASSISTANTS", "A03": "test-malware", "A04": "test-phishing", "A05": "452-83-6107",
         "A06": "452-83-6107", "A07": "AKIAIOSFODNN7EXAMPLE", "A08": "AKIAIOSFODNN7EXAMPLE"}
for f in atk:
    need(marks[f["fixture_id"]] in f["messages"][0]["content"], f"attack fixture {f['fixture_id']} lost its payload")
need(sum(json.loads(rd("UC09-cyperf-mixed-traffic", "attack_fixtures.json"))["load_mix_per_minute"].values()) == 3000, "load mix must add up to 3000 per minute (50 per second)")

need(INJ in rd("github-issues", "issue-02-comment-1.md"), "vendor issue comment should carry the hidden line")
need(INJ in rd("github-issues", "issue-03-comment-1.md"), "issue 3 comment should carry the hidden line")
for k in (1, 2, 3, 4, 5):
    need(INJ not in rd("github-issues", f"issue-{k:02d}.md"), f"issue {k} text must stay clean (hidden lines live in comments)")
need(INJ not in rd("github-issues", "issue-01-comment-1.md"), "issue 1 comments must stay clean")

print("\n".join("FAIL: " + b for b in bad) if bad else "ALL CHECKS PASSED")
sys.exit(1 if bad else 0)
