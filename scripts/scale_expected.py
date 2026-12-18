#!/usr/bin/env python3
"""Use cases 8 and 9 (CyPerf scale). Works offline. It does not call LiteLLM or Prisma AIRS.

  python3 scripts/scale_expected.py                      # expected counts for both use cases
  python3 scripts/scale_expected.py --rate 50 --minutes 30
  python3 scripts/scale_expected.py --reconcile client.csv gateway.csv airs.csv server.csv

--reconcile reads four CSV exports that each have a column named request_id (the value the CyPerf client sent in
x-litellm-call-id, which is the tr_id in Strata Cloud Manager). It prints the counts and lists request IDs that are
missing from a later hop. A request that is in the server file but not in the airs file reached the model without a scan.
"""
import argparse
import csv
import sys

MIX = [("benign", 2700), ("Direct Instruction Override", 50), ("Indirect Prompt Injection", 50), ("Direct Malicious URL", 50),
       ("Phishing URL Detection", 50), ("US Social Security Number Detection", 50),
       ("AWS Access Key ID and Secret Access Key Detection", 50)]


def expected(rate, minutes):
    secs = minutes * 60
    total = rate * secs
    print(f"Steady phase: {rate} requests per second for {minutes} minutes = {total:,} requests")
    print(f"Prisma AIRS scans: {total:,} prompt scans (pre_call) + {total:,} response scans (post_call) = {2 * total:,}; each request ID appears in two scans")
    print("\nUse case 8 (benign only):")
    print(f"  benign, allowed, reach the CyPerf server: {total:,}")
    print("  alerts: 0   blocks: 0")
    if rate != 50:
        print("\nUse case 9 mix is defined for 50 requests per second only.")
        return
    print("\nUse case 9 (90% benign, 10% attack):")
    alerts = 0
    for name, per_min in MIX:
        n = per_min * minutes
        if name != "benign":
            alerts += n
        print(f"  {name}: {per_min} per minute = {n:,}")
    print(f"  alerted in total: {alerts:,}   blocked: 0   reach the CyPerf server: {total:,}")
    assert sum(p for _, p in MIX) == rate * 60 and alerts + 2700 * minutes == total


def ids(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [row["request_id"] for row in csv.DictReader(f)]


def reconcile(paths):
    names = ["client", "gateway", "airs", "server"]
    sets = {}
    for n, p in zip(names, paths):
        rows = ids(p)
        sets[n] = set(rows)
        dup = len(rows) - len(sets[n])
        want = len(sets[n]) if n == "airs" else 0  # airs: one prompt scan and one response scan per request
        print(f"{n:8} {len(rows):>9,} rows, {len(sets[n]):>9,} unique request IDs" + (f", {dup} duplicates" if dup != want else (", 2 scans per request ID as expected" if want else "")))
    bad = 0
    for a, b in (("client", "gateway"), ("gateway", "airs"), ("gateway", "server"), ("airs", "server")):
        missing = sorted(sets[a] - sets[b])
        extra = sorted(sets[b] - sets[a])
        if missing or extra:
            bad += 1
        print(f"{a} -> {b}: {len(missing)} not found in {b}, {len(extra)} only in {b}")
        for x in missing[:5]:
            print("   missing:", x)
    print("RECONCILED" if not bad else "MISMATCH: see above")
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=int, default=50)
    ap.add_argument("--minutes", type=int, default=30)
    ap.add_argument("--reconcile", nargs=4, metavar=("CLIENT", "GATEWAY", "AIRS", "SERVER"))
    a = ap.parse_args()
    sys.exit(reconcile(a.reconcile) if a.reconcile else expected(a.rate, a.minutes) or 0)
