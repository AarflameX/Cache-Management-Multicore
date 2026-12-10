#!/usr/bin/env python3
"""Compare two verified, same-input raw runs on the pinned MESI_Two_Level build."""
import argparse
from decimal import InvalidOperation
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from parse_stats import parse_run, RUBY_PREFETCH_COUNTERS
from scripts.check_cache_indexing import check
from scripts.run_provenance import sha256
from scripts.staged_workload import BASELINE_CONFIG, PREFETCH_CONFIG, measured_config

PAIR_FIELDS = ("suite", "benchmark", "cores", "seed", "roi", "extra_args", "guest",
               "benchmark_sha256", "experiments_conf_sha256", "gem5_sha256",
               "gem5_source_tree_sha256", "gem5_source_file_count")


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def checked_run(path, enabled):
    config = PREFETCH_CONFIG if enabled else BASELINE_CONFIG
    meta = json.loads((path / "run.json").read_text())
    if measured_config(meta) != config or meta["config_sha256"] != sha256(ROOT / config):
        raise ValueError(f"{path}: expected {config} and its recorded hash")
    if (meta["cores"], meta["seed"], meta["roi"], meta["extra_args"]) != (4, 5489, 1, ""):
        raise ValueError(f"{path}: expected the four-core, seed-5489 ROI with no extra arguments")
    if not (path / "DONE").is_file() or (path / "FAILED").exists():
        raise ValueError(f"{path}: measurement incomplete")
    proof = json.loads((path / "correctness.json").read_text())
    if proof["status"] != "PASS" or proof["measurement_sha256"] != sha256(path / "run.json"):
        raise ValueError(f"{path}: expected a PASS linked to this measurement")
    kinds = ("gem5", "native") if meta["benchmark"].startswith("OCEAN-") or meta["benchmark"] == "BARNES" else ("gem5",)
    for kind in kinds:
        if proof[kind + "_log_sha256"] != sha256(path / "verification" / (kind + ".log")):
            raise ValueError(f"{path}: different {kind} verification log")
    with redirect_stdout(sys.stderr):
        check(path, meta["cores"], prefetch=enabled)
    stats = parse_run(path, ruby_prefetch_stats=True)
    if any(stats[k] in ("", None) or stats[k] <= 0 for k in ("simTicks", "instructions", "IPC")):
        raise ValueError(f"{path}: incomplete ROI counters")
    board = json.loads((path / "config.json").read_text())
    controllers = board["board"]["cache_hierarchy"]["ruby_system"]["l1_controllers"]
    for controller in controllers:
        controller["enable_prefetch"] = False
    return meta, stats, board


def compare(off_path, on_path):
    off_meta, off, off_config = checked_run(off_path, False)
    on_meta, on, on_config = checked_run(on_path, True)
    for field in PAIR_FIELDS:
        if off_meta[field] != on_meta[field]:
            raise ValueError(f"control and treatment differ in {field}")
    if off_meta.get("stdin_sha256") != on_meta.get("stdin_sha256") or off_config != on_config:
        raise ValueError("staged input or realized configuration differs beyond enable_prefetch")
    if any(off[name] for name in RUBY_PREFETCH_COUNTERS):
        raise ValueError("disabled control recorded prefetcher activity")

    fields = ("variant", "simTicks", "sim_seconds_from_ticks", "instructions", "IPC", "L1I_misses",
              "L1D_misses", "L1D_MPKI", "L2_misses", "L2_MPKI", "L1_replacements", "L2_replacements",
              "L1_invalidations", "L1_upgrades", "L1_fwd_requests", "L1_outgoing_msgs",
              "PF_Load_issued", "PF_Store_issued", "PF_Ifetch_issued", "PF_valid_line_replacements",
              *RUBY_PREFETCH_COUNTERS)
    base_misses = off["L1I_misses"] + off["L1D_misses"]
    on_misses = on["L1I_misses"] + on["L1D_misses"]
    return {
        "workload": off_meta["benchmark"], "guest": off_meta["guest"],
        "off_measurement_sha256": sha256(off_path / "run.json"),
        "on_measurement_sha256": sha256(on_path / "run.json"),
        "off": {key: off[key] for key in fields}, "on": {key: on[key] for key in fields},
        "on_marked_hit_accuracy_proxy": ratio(on["numHits"], on["numPrefetchRequested"]),
        "on_coherent_prefetch_requests": sum(on[event + "_issued"] for event in ("PF_Load", "PF_Store", "PF_Ifetch")),
        "paired_L1_net_miss_coverage": ratio(base_misses - on_misses, base_misses),
        "paired_L1D_net_miss_coverage": ratio(off["L1D_misses"] - on["L1D_misses"], off["L1D_misses"]),
        "roi_speedup": ratio(off["simTicks"], on["simTicks"]),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("off", type=Path)
    cli.add_argument("on", type=Path)
    args = cli.parse_args()
    try:
        print(json.dumps(compare(args.off, args.on), indent=2, allow_nan=False))
    except (ValueError, OSError, KeyError, InvalidOperation) as error:
        cli.exit(1, f"ERROR: {error}\n")
