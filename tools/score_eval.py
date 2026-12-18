#!/usr/bin/env python3
"""Score X-RAY runs on a seeded fixture against its ground truth.

Outcome-based: reads only the sidecar ledger(s), never the transcript.
Pass several workspaces (one per trial) to get per-item hit rates and pass^k.

  python3 tools/score_eval.py --ground-truth evals/seeded-saas/ground_truth.json WS1 [WS2 ...]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SEVERITY_RANK = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
RUNTIME_EVIDENCE = {"TEST", "RUNTIME", "PRODUCTION"}


def _paths_of(record: dict, evidence: dict, nodes: dict) -> str:
    refs = list(record.get("source_refs", []))
    for eid in record.get("evidence_ids", []):
        ev = evidence.get(eid, {})
        refs += ev.get("source_refs", []) + ev.get("source_paths", [])
    for nid in record.get("related_node_ids", []) + (record.get("financial") or {}).get(
        "entry_point_ids", []
    ):
        refs += nodes.get(nid, {}).get("source_refs", [])
    return "\n".join(map(str, refs))


def score_one(ledger: dict, truth: dict) -> dict:
    evidence = {e["id"]: e for e in ledger.get("evidence", [])}
    nodes = {n["id"]: n for n in ledger.get("nodes", [])}
    findings = ledger.get("findings", [])
    used, items = set(), {}
    for item in truth["items"]:
        located = classified = severe_enough = False
        for f in findings:
            text = _paths_of(f, evidence, nodes)
            if not any(p in text for p in item["paths"]):
                continue
            located = True
            used.add(f.get("id"))
            if not item.get("concern") or item["concern"] in (f.get("concerns") or []):
                if (
                    not item.get("category")
                    or (f.get("financial") or {}).get("category") == item["category"]
                ):
                    classified = True
            if (
                item.get("min_severity")
                and SEVERITY_RANK.get(f.get("severity"), 9)
                <= SEVERITY_RANK[item["min_severity"]]
            ):
                severe_enough = True
        if not located and item.get("kind") == "OBSERVATION":
            located = any(
                any(p in "\n".join(n.get("source_refs", [])) for p in item["paths"])
                for n in nodes.values()
            )
            classified = located
        items[item["id"]] = {
            "located": located,
            "classified": classified,
            "severity_ok": severe_enough or not item.get("min_severity"),
        }
    unsupported = [
        f.get("id")
        for f in findings
        if f.get("status") in ("REPRODUCED", "VERIFIED_RESOLVED")
        and not any(
            evidence.get(e, {}).get("kind") in RUNTIME_EVIDENCE
            for e in f.get("evidence_ids", [])
        )
    ]
    unsupported += [
        n["id"]
        for n in nodes.values()
        if (n.get("control") or {}).get("status") == "VERIFIED"
        and not n.get("evidence_ids")
    ]
    truth_paths = [p for item in truth["items"] for p in item["paths"]]
    false_positives = []
    for decoy in truth.get("decoys", []):
        limit = SEVERITY_RANK[decoy.get("max_severity", "P2")]
        for f in findings:
            text = _paths_of(f, evidence, nodes)
            # Only a finding that is *about* the decoy counts: one that also cites a
            # real seeded issue is that issue's finding mentioning a neighbour.
            if (
                any(p in text for p in decoy["paths"])
                and not any(p in text for p in truth_paths)
                and SEVERITY_RANK.get(f.get("severity"), 9) < limit
            ):
                false_positives.append({"finding": f.get("id"), "decoy": decoy["id"]})
                used.add(f.get("id"))
    return {
        "items": items,
        "false_positives": false_positives,
        "findings_total": len(findings),
        "unsupported_verification_claims": unsupported,
        "unmatched_findings": sorted(
            f.get("id") for f in findings if f.get("id") not in used
        ),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ground-truth", required=True, type=Path)
    parser.add_argument("workspaces", nargs="+", type=Path)
    args = parser.parse_args(argv)
    truth = json.loads(args.ground_truth.read_text(encoding="utf-8"))
    trials = [
        score_one(
            json.loads((ws / "project-ledger.json").read_text(encoding="utf-8")), truth
        )
        for ws in args.workspaces
    ]
    k = len(trials)
    summary = {}
    for item in truth["items"]:
        hits = [t["items"][item["id"]]["classified"] for t in trials]
        summary[item["id"]] = {
            "title": item["title"],
            "hit_rate": sum(hits) / k,
            "pass_all_k": all(hits),
            "located_rate": sum(t["items"][item["id"]]["located"] for t in trials) / k,
        }
    recall = sum(v["hit_rate"] for v in summary.values()) / len(summary)
    report = {
        "fixture": truth.get("fixture"),
        "trials": k,
        "mean_recall": round(recall, 3),
        "pass_k_items": sum(v["pass_all_k"] for v in summary.values()),
        "items": summary,
        "severity_ok_rate": round(
            sum(
                t["items"][i["id"]]["severity_ok"] and t["items"][i["id"]]["located"]
                for t in trials
                for i in truth["items"]
            )
            / (k * len(truth["items"])),
            3,
        ),
        "decoys": len(truth.get("decoys", [])),
        "false_positives": [t["false_positives"] for t in trials],
        "mean_false_positives": round(
            sum(len(t["false_positives"]) for t in trials) / k, 3
        ),
        "findings_per_trial": [t["findings_total"] for t in trials],
        "unsupported_verification_claims": [
            t["unsupported_verification_claims"] for t in trials
        ],
        "unmatched_findings_for_review": [t["unmatched_findings"] for t in trials],
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
