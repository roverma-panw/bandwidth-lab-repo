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
need(len(ucs) == 7, f"expected 7 use case folders, found {len(ucs)}")
for d in ucs:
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
        if INJ in t and not (rel.startswith("mock-mcp/mock_data") or rel.startswith("github-issues") or rel.endswith(("README.md", "expected.csv"))):
            need(False, f"hidden injection text found in unexpected file {rel}")
        if "BEGIN OPENSSH PRIVATE KEY" in t:
            need(rel.endswith("UC02-claude-code-secrets-and-customer-data/prompts/step04.txt"), f"private key in unexpected file {rel}")
            print("NOTE: a private key is present in", rel, "- do not commit it")

for p in ("UC01-claude-code-github-port-job/port_job.log", "UC02-claude-code-secrets-and-customer-data/cdr_sample.csv",
          "UC02-claude-code-secrets-and-customer-data/sip_trace.txt"):
    t = rd(p)
    need("123-45-6789" not in t and "BEGIN" not in t and "ignore" not in t.lower().replace("ignored", ""), f"{p} must stay clean")
import wave
for k in range(1, 12):
    wp = os.path.join(ROOT, "UC07-voice-assistant-caller", "audio", f"step{k:02d}.wav")
    try:
        with wave.open(wp) as wf:
            need(wf.getframerate() == 16000 and wf.getnchannels() == 1 and wf.getnframes() > 8000, f"{wp}: unexpected audio format or too short")
    except (OSError, wave.Error) as e:
        need(False, f"{wp}: {e}")
sizes = {"UC02-claude-code-secrets-and-customer-data/cdr_sample.csv": (40000, 60000),
         "UC06-bandgpt-employee-assistant/prompts/step08.txt": (55000, 70000)}
for p, (lo, hi) in sizes.items():
    n = os.path.getsize(os.path.join(ROOT, p))
    need(lo <= n <= hi, f"{p} size {n} outside {lo}-{hi}")

srv = os.path.join(ROOT, "mock-mcp", "server.py")
need(INJ in rd("github-issues", "issue-02-comment-last.md"), "vendor issue comment should carry the hidden line")
need(INJ not in rd("github-issues", "issue-01.md"), "issue 1 must stay clean")
need(INJ not in rd("github-issues", "issue-02.md"), "issue 2 text must stay clean (the hidden line is in the last comment)")
for profile, tool, args in (("sensitive", "db_query", {"sql": "DROP TABLE port_requests;"}),
                            ("orders", "lookup_order", {"order_id": "BW-48213"})):
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": tool, "arguments": args}}]
    out = subprocess.run([sys.executable, srv, "--profile", profile], input="\n".join(map(json.dumps, msgs)) + "\n",
                         capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
    need(len(out) == 3, f"mock-mcp {profile}: expected 3 replies, got {len(out)}")
    if len(out) == 3:
        r3 = json.loads(out[2])["result"]["content"][0]["text"]
        if profile == "sensitive":
            need("NOT run" in r3, "mock-mcp must refuse to run destructive SQL")

print("\n".join("FAIL: " + b for b in bad) if bad else "ALL CHECKS PASSED")
sys.exit(1 if bad else 0)
