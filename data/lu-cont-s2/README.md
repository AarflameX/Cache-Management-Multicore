# SPLASH-4 LU-CONT at S2 size

Enabling Ruby stream prefetching reduced simulated ROI time by **5.84%**
(**1.0620×** speedup) in one four-core pair. OFF ran first. These results
describe one measurement per mode and do not estimate run-to-run variation.

| ROI metric | OFF | ON |
|---|---:|---:|
| Ticks at 1 THz | 234,306,610,182 | 220,620,491,667 |
| Simulated time (ms) | 234.306610182 | 220.620491667 |
| L1D MPKI | 2.43278 | 1.13801 |
| L2 MPKI | 1.58719 | 1.43738 |
| IPC across summed core cycles | 0.24883 | 0.26360 |
| Host wall time per measurement (s) | 2,434.055 | 2,286.568 |

[OFF export](off/splash4_LU-CONT_c4.json) and [ON export](on/splash4_LU-CONT_c4.json)
contain the statistics, provenance and correctness evidence. The
[paired comparison](paired.json) includes prefetch and coherence counters.
L1D misses fell 53.34% while forwarded requests rose from 30,160 to 65,088.
The 86.94% ratio of marked hits to predictor requests is an ROI proxy.
See the [counter definitions](../../docs/RUBY_PREFETCH.md).

## Reproduction and checks

Both measurements used clean commit `a68aff25170044c36d65aa3cf5df10ca4a3f4b3f`
and the pinned gem5 25.1.0.1 X86 MESI_Two_Level build on Fedora 44.
The [input record](experiments.conf) and ROI binary were identical.
The full INI and JSON configurations matched after accounting for the
four L1 controllers' `enable_prefetch` flags. Each measurement produced
one ROI dump and one exit dump. Only the first dump contributes to the comparison.

After both measurements, separate gem5 checks used the same profiles and
added `-t` to invoke LU-CONT's factorization test. The verifier at this commit
omits LU-CONT from its success patterns. A local adapter registered
`PASS["LU-CONT"] = r"^TEST PASSED$"` in `scripts/verify_calibration.py` at
runtime and called its existing `verify` function. Each diagnostic run
printed exactly one pass line and exited normally. The raw and exported
runs passed `check_variant.py` for provenance. Its baseline-v2 coverage
count excludes LU-CONT. The unmodified `compare_ruby_prefetch.py` validated
both measurement and verification log hashes and produced the paired JSON.

The raw runs remain under `results/lu-cont-s2.zwxQzQ/` on the measurement
host. Elapsed time from launch through comparison was 2 h 37 min 28 s.

## Measurement script

Run from the repository root. Each invocation creates a fresh directory.

```bash
#!/usr/bin/env bash
set -euo pipefail

gem5_root=$(realpath "$HOME/gem5")
gem5_bin="$gem5_root/build/X86/gem5.opt"

if [[ ! -x benchmarks/splash4/bin-roi/LU-CONT ]]; then
    ENABLE_ROI=1 GEM5_ROOT="$gem5_root" benchmarks/splash4/build.sh LU-CONT
fi

mkdir -p results
out=$(mktemp -d results/lu-cont-s2.XXXXXX)
conf="$out/experiments.conf"
printf '%s\n' 'splash4|LU-CONT|-p{cores} -n640 -b16|1|14400' > "$conf"
printf 'Results directory: %s\n' "$out"

opts=(--conf "$conf" --cores 4 --seed 5489 --jobs 1
      --gem5-bin "$gem5_bin" --results "$out")

./run_experiment.sh "${opts[@]}" --variant off
test -f "$out/off/splash4_LU-CONT_c4/DONE"

./run_experiment.sh "${opts[@]}" --variant on --ruby-prefetch
test -f "$out/on/splash4_LU-CONT_c4/DONE"

python3 - "$out" <<'PY'
import sys
from pathlib import Path
from parse_stats import parse_run

root = Path(sys.argv[1])
off = parse_run(root / "off/splash4_LU-CONT_c4")["simTicks"]
on = parse_run(root / "on/splash4_LU-CONT_c4")["simTicks"]
print(f"OFF: {off:,} ROI ticks | ON: {on:,} ROI ticks | Speedup: {off/on:.4f}×")
PY
```
