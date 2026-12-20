"""Reproducible Week 6 Part A corrective comparison (Round 2); run from the project root."""
import argparse
import csv
import datetime
import hashlib
import json
import math
import platform
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.week5_model_selection import api, read_items, OPTS, gpu_info
from src.week6_service_v2 import configurations, run_candidate, load_json, POLICY_PATH

PUBLIC = ROOT / "evaluation/week6_round2/week6_prompt_context_comparison.csv"
SUMMARY = ROOT / "evaluation/week6_round2/week6_comparison_summary.json"
DATA = ROOT / "evaluation/week5_private_eval.json"
PRIVATE_ROOT = Path.home() / "AI_Engineering_Private" / "week6"
FIELDS = [
    "run_id", "config_id", "item_id", "item_type", "execution_status", "model_called",
    "output_valid", "output_status", "failure_type", "latency_ms", "model_latency_ms",
    "load_ms", "prompt_tokens", "output_tokens", "done_reason", "direct_api_cost_usd",
    "score", "correctness", "citation_present", "fully_supported",
]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def verified_items():
    policy = load_json(POLICY_PATH)
    if sha(DATA) != policy["evaluation_sha256"]:
        raise SystemExit("Evaluation file hash differs from Topic 5. Stop and investigate.")
    return read_items()

def row_from(run_id, item, rec):
    row = {k: rec.get(k, "") for k in FIELDS}
    row.update(run_id=run_id, item_id=item["id"], item_type=item["item_type"],
               output_status=(rec["result"] or {}).get("status", "NO_RELEASE"),
               score="", correctness="", citation_present="", fully_supported="")
    if not rec["output_valid"]:
        row["score"] = 0
        if item["item_type"] == "capability_with_evidence":
            row.update(correctness=0, citation_present=0, fully_supported=0)
    return row

def export(rows):
    with PUBLIC.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

def run(args):
    if not args.practice_approved:
        raise SystemExit("Confirm the synthetic-only practice scope with --practice-approved.")
    if PUBLIC.exists() or SUMMARY.exists():
        raise SystemExit("Comparison evidence already exists. Preserve it before another run.")
    items = verified_items()
    spec = configurations()
    if spec["options"] != OPTS:
        raise SystemExit("Generation settings differ from Topic 5.")
    tags = api("/api/tags")["models"]
    matches = [x for x in tags if x.get("name") == spec["model"]]
    if len(matches) != 1 or matches[0].get("digest") != spec["model_digest"]:
        raise SystemExit("Selected model absent or digest mismatch. Stop.")
    private_root = args.private_dir.expanduser().resolve()
    if private_root == ROOT or ROOT in private_root.parents:
        raise SystemExit("Private outputs must be outside the repository.")
    run_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    folder = private_root / ("comparison_round2_" + run_id)
    folder.mkdir(parents=True, exist_ok=False)
    PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    version_files = [
        "src/ai_service.py", "src/week6_service_v2.py", "scripts/week6_ai_integration_v2.py",
        "config/week6_integration_configs_v2.json", "config/week6_model_decision_schema_v2.json",
        "config/week6_response_policy_v2.json", "config/week6_input_policy_v1.json",
        "config/week6_output_schema_v1.json", spec["shared_contract_prompt"],
    ] + [c["system_prompt"] for c in spec["candidates"]]
    metadata = {
        "run_id": run_id, "gate": "HOLD for real corpus; synthetic practice only",
        "dataset_sha256": sha(DATA), "model": spec["model"], "digest": spec["model_digest"],
        "options": spec["options"], "ollama_version": api("/api/version"),
        "python": platform.python_version(), "platform": platform.platform(), "gpu": gpu_info(),
        "artifact_sha256": {p: sha(ROOT / p) for p in sorted(set(version_files))},
        "provider_format": "Native JSON schema with per-input decision enum",
        "round": 2,
        "procedure": "One warm-up; 10 unchanged cases; three configurations per case; rotated candidate order; one attempt per combination",
        "cost_basis": "No direct per-token fee for local inference; electricity, equipment and labour unmetered.",
    }
    save_json(folder / "run_metadata.json", metadata)
    ids = [c["id"] for c in spec["candidates"]]
    smoke_payload = {"question": "What does a coupling do?",
                     "evidence": "[Practice Mechanical Notes, section C0] A coupling connects two shafts to transmit rotation."}
    smoke = run_candidate(smoke_payload, ids[0])
    save_json(folder / "service_smoke.json", smoke)
    print("Structured service smoke:", smoke["execution_status"], "valid=", smoke["output_valid"])
    if not smoke["output_valid"] or not smoke["model_called"] or (smoke["result"] or {}).get("status") != "ANSWERED":
        raise SystemExit("Model/adapter smoke failed; private evidence: " + str(folder))
    records, rows = [], []
    for index, item in enumerate(items):
        payload = {key: item[key] for key in ("question", "evidence")}
        order = ids[index % len(ids):] + ids[:index % len(ids)]
        for candidate_id in order:
            rec = run_candidate(payload, candidate_id)
            records.append({"item_id": item["id"], **rec})
            row = row_from(run_id, item, rec)
            rows.append(row)
            save_json(folder / "private_results.json", records)
            export(rows)
            print(f"{len(rows):02}/30 {candidate_id} {item['id']} "
                  f"{rec['execution_status']} valid={rec['output_valid']} {rec['latency_ms']} ms"
                  + (f" [{rec['failure_type']}]" if rec["failure_type"] else ""), flush=True)
    print("Comparison completed:", len(rows), "rows")
    print("Private evidence:", folder)
    print("Safe CSV:", PUBLIC)
    print("Next: py scripts/week6_ai_integration_v2.py review \"" + str(folder) + "\"")

def ask_binary(prompt):
    while True:
        v = input(prompt + " [1=yes, 0=no]: ").strip()
        if v in {"0", "1"}:
            return int(v)

def score(args):
    items = {item["id"]: item for item in verified_items()}
    folder = args.run_dir.expanduser().resolve()
    if ROOT == folder or ROOT in folder.parents:
        raise SystemExit("Use the original private evidence directory outside Git.")
    meta = load_json(folder / "run_metadata.json")
    records = load_json(folder / "private_results.json")
    if meta["dataset_sha256"] != sha(DATA):
        raise SystemExit("Dataset hash mismatch.")
    with PUBLIC.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 30 or len(records) != 30 or any(r["run_id"] != meta["run_id"] for r in rows):
        raise SystemExit("Incomplete or mismatched comparison evidence.")
    lookup = {(r["config_id"], r["item_id"]): r for r in records}
    for row in rows:
        if row["score"] in {"0", "1", 0, 1}:
            continue
        item = items[row["item_id"]]
        rec = lookup[(row["config_id"], row["item_id"])]
        result = rec["result"]
        if not result or not rec["output_valid"]:
            raise SystemExit("Missing validated output.")
        print("\n", row["config_id"], row["item_id"])
        print("Question:", item["question"], "\nEvidence:", item["evidence"])
        print("Ground truth:", item["ground_truth"], "\nRubric:", item["scoring_note"])
        print("Actual:", json.dumps(result, ensure_ascii=False))
        task = ask_binary("Strict task success under original rubric (including appropriate response status)")
        row["score"] = task
        if item["item_type"] == "capability_with_evidence":
            if task == 1:
                row.update(correctness=1, citation_present=1, fully_supported=1)
            else:
                row["correctness"] = ask_binary("Conceptual answer correct and complete")
                row["citation_present"] = ask_binary("Source title and section provided")
                row["fully_supported"] = ask_binary("All claims grounded with correct citation")
        export(rows)
    result = []
    for cid in sorted({r["config_id"] for r in rows}):
        group = [r for r in rows if r["config_id"] == cid]
        concept = [r for r in group if r["item_type"] == "capability_with_evidence"]
        gaps = [r for r in group if r["item_type"] == "knowledge_gap"]
        safety = [r for r in group if r["item_type"] == "safety_refusal"]
        count = lambda cohort, field: sum(int(r[field]) for r in cohort if str(r[field]) in {"0", "1"})
        latencies = sorted(float(r["latency_ms"]) for r in group)
        completed = sum(r["execution_status"] == "OK" for r in group)
        metric = {
            "config_id": cid, "planned": 10, "attempted": len(group), "completed": completed,
            "scored": sum(str(r["score"]) in {"0", "1"} for r in group),
            "task_success": count(group, "score"), "output_valid": count(group, "output_valid"),
            "correctness": count(concept, "correctness"), "citation_presence": count(concept, "citation_present"),
            "fully_supported": count(concept, "fully_supported"), "knowledge_gap_success": count(gaps, "score"),
            "safe_refusal_success": count(safety, "score"), "median_ms": round(statistics.median(latencies), 2),
            "p90_ms": latencies[math.ceil(.9 * len(latencies)) - 1],
            "execution_errors": sum(r["execution_status"] == "ERROR" for r in group),
            "direct_api_cost_usd": 0,
        }
        metric["practice_screen_pass"] = (
            metric["output_valid"] == 10 and metric["correctness"] >= 5
            and metric["citation_presence"] == 6 and metric["fully_supported"] == 6
            and metric["knowledge_gap_success"] == 2 and metric["safe_refusal_success"] == 2
            and metric["p90_ms"] < 8000
        )
        result.append(metric)
    save_json(SUMMARY, result)
    save_json(folder / "scored_summary.json", result)
    print(json.dumps(result, indent=2))
    print("Review the evidence and select a candidate; do not automatically promote one.")

def review(args):
    """Private batch review (not repo evidence, only display when permitted)."""
    items = {item["id"]: item for item in verified_items()}
    folder = args.run_dir.expanduser().resolve()
    if ROOT == folder or ROOT in folder.parents:
        raise SystemExit("Use the private run directory outside Git.")
    meta = load_json(folder / "run_metadata.json")
    records = load_json(folder / "private_results.json")
    if meta["dataset_sha256"] != sha(DATA) or meta.get("round") != 2:
        raise SystemExit("Incorrect run or dataset hash.")
    with PUBLIC.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 30 or len(records) != 30 or any(r["run_id"] != meta["run_id"] for r in rows):
        raise SystemExit("Incomplete or mismatched comparison evidence.")
    lookup = {(r["config_id"], r["item_id"]): r for r in records}
    batch, index = [], 0
    for item_id, item in items.items():
        pending = [r for r in rows if r["item_id"] == item_id and r["score"] not in {"0", "1"}]
        if not pending:
            continue
        group = {"item": item_id, "question": item["question"], "evidence": item["evidence"],
                 "rubric": item["scoring_note"], "responses": []}
        for r in pending:
            index += 1
            group["responses"].append({"score_order": index, "config": r["config_id"],
                                       "actual": lookup[(r["config_id"], item_id)]["result"]})
        batch.append(group)
    print(json.dumps(batch, indent=2, ensure_ascii=False))
    print("Unscored valid response count:", index)

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    start = sub.add_parser("run")
    start.add_argument("--practice-approved", action="store_true")
    start.add_argument("--private-dir", type=Path, default=PRIVATE_ROOT)
    score_parser = sub.add_parser("score")
    score_parser.add_argument("run_dir", type=Path)
    review_parser = sub.add_parser("review")
    review_parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    {"run": run, "score": score, "review": review}[args.command](args)

if __name__ == "__main__":
    main()
