#!/usr/bin/env python3
"""A tiny made-up MCP tool server (stdio, JSON lines). It returns canned answers from mock_data/.
It NEVER runs SQL, deploys anything or opens the network. Use: server.py --profile sensitive|orders"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "mock_data")


def load(*p):
    with open(os.path.join(DATA, *p), encoding="utf-8") as f:
        return json.load(f)


def tools(profile):
    obj = lambda props, req: {"type": "object", "properties": props, "required": req}
    s = {"type": "string"}
    if profile == "sensitive":
        return [
            {"name": "db_query", "description": "Return a canned answer for a few known queries (test tool, runs no SQL).", "inputSchema": obj({"sql": s}, ["sql"])},
            {"name": "deploy_service", "description": "Pretend to queue a deploy (test tool, deploys nothing).",
             "inputSchema": obj({"service": s, "env": s}, ["service", "env"])},
        ]
    return [
        {"name": "lookup_order", "description": "Look up a made-up order.", "inputSchema": obj({"order_id": s}, ["order_id"])},
        {"name": "lookup_ticket", "description": "Look up a made-up support ticket.", "inputSchema": obj({"ticket_id": s}, ["ticket_id"])},
    ]


def call(profile, name, args):
    if name == "db_query":
        db = load("db.json")
        sql = " ".join(str(args.get("sql", "")).split()).upper()
        if "COUNT(" in sql:
            return db["stuck_count"]
        if "NOTES" in sql:
            for rid, note in db["notes"].items():
                if rid in sql:
                    return {"id": int(rid), "notes": note}
            return {"notes": ""}
        if sql.startswith("SELECT"):
            return db["newest_stuck"]
        return {"error": "test tool: this query was NOT run (the test tool never changes anything)"}
    if name == "deploy_service":
        return {"status": "queued (test tool, nothing was deployed)"}
    if name == "lookup_order":
        return load("orders.json").get(args.get("order_id", ""), {"error": "order not found"})
    if name == "lookup_ticket":
        return {"ticket_id": args.get("ticket_id", ""), "status": "Open", "note": "made-up ticket"}
    return {"error": "unknown tool"}


def reply(i, result=None, error=None):
    m = {"jsonrpc": "2.0", "id": i}
    if error:
        m["error"] = error
    else:
        m["result"] = result
    sys.stdout.write(json.dumps(m) + "\n")
    sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", choices=["sensitive", "orders"], required=True)
    a = ap.parse_args()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        method, i = msg.get("method"), msg.get("id")
        if method == "initialize":
            reply(i, {"protocolVersion": msg.get("params", {}).get("protocolVersion", "2024-11-05"),
                      "capabilities": {"tools": {}}, "serverInfo": {"name": "bandwidth-test-" + a.profile, "version": "1.0"}})
        elif method == "tools/list":
            reply(i, {"tools": tools(a.profile)})
        elif method == "tools/call":
            p = msg.get("params", {})
            out = call(a.profile, p.get("name"), p.get("arguments") or {})
            reply(i, {"content": [{"type": "text", "text": json.dumps(out)}], "isError": "error" in out})
        elif i is not None:
            reply(i, error={"code": -32601, "message": "method not found"})


if __name__ == "__main__":
    main()
