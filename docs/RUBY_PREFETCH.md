# Phase 3 · Built-in Ruby stream prefetching

**Ready for a controlled S2 experiment on Person 1’s five accepted workloads.** The treatment enables the existing Ruby stream prefetcher on all four private L1 controllers. The disabled control uses the original configuration file, SHA-256 `ad501413c4d1c2920ea452c2a8f2bf284232bef3f4ec68b10927e7b2b51b2cad`. No change to gem5 or its executable is required. The eight-workload study still includes BFS, RADIX and OCEAN-NOCONT once their baseline provenance clears. This investigation measured only small correctness smokes. [Baseline dispositions and controls](../audit/final-baseline/REPORT.md)

## What the pinned implementation does

We inspected the local v25.1.0.1 source at `c8222cc67a399bfc01e8658dd14b30d5bfd634f9`. The actual measurement binary is the X86/MESI_Two_Level build, SHA-256 `1d5b2fce44217b9c7c6a6118a6275b0ba591b89d7fdcb3c4c0c279c272f44e8a`. Its audited source fingerprint is `56a03a9961b9f08072b25768637502907977cd537dd614c95e351746e0c10546` over 7,542 files.

1. **Train on physical cache-line misses.** Each core’s split L1I/L1D controller owns one predictor. Selected NP/I demand transitions call `observeMiss(line, type)` when `enable_prefetch` is true. Instruction fetches, data loads and stores can train it. A store upgrade on a shared line, for example, follows a different transition. A miss matching a tracked stream is handled before consulting the training filters.
2. **Detect streams.** The predictor checks the positive unit-stride filter, then its negative counterpart, then a same-page non-unit-stride filter. The first two remember the next expected line and allocate after at least `train_misses` matching predictions. The last remembers the preceding byte delta on a page, resets its hit count on a delta change and allocates after **more than** `train_misses` matching deltas. A non-unit stride is converted to units of whole lines. This is one address-stream predictor. Its forward-unit path predicts the adjacent line after training. This configuration exposes no independent always-next-line switch, stride-only switch, per-PC stride table or classic-prefetcher policy selector.
3. **Predict and enqueue.** Allocation chooses an invalid stream first, then the least recently used stream by its recorded use cycle. It retains the training request’s type and issues the configured number of startup predictions. A marked-line first hit or qualifying partial hit can extend a matching stream by one stride. The default stops a stream at a 4 KiB page boundary. `enqueuePrefetch` places a RubyRequest in the L1 optional queue with one controller cycle of delay.
4. **Issue coherence requests.** The optional queue translates the retained type into PF_Load, PF_Ifetch or PF_Store. A request in NP/I allocates a line and transient buffer entry and sends GETS, GET_INSTR or GETX to the address-selected L2 bank. Several resident/transient cases simply pop the queue. A full target set can trigger PF_L1_Replacement, with the pending address retried after space is available. A predictor request therefore need not produce a network request. The store path can acquire exclusive ownership and induce invalidations.
5. **Fill, merge and evict.** The controller installs data in the normal L1D or L1I arrays and follows MESI data, acknowledgement, unblock, forwarding and invalidation transitions. It can convert an in-flight PF transient to an ordinary demand transient and call `observePfMiss`. Designated completions set the cache entry’s `isPrefetch` bit. A qualifying demand hit calls `observePfHit` once and clears the bit. Some paths, including PF_IS receiving DataS_fromL1, install a line without marking it. A valid eviction caused by a prefetch follows the protocol’s usual coherence actions for its victim state.

The ROI reset clears counters while preserving cache and predictor state. Training and requests can start before the measured kernel. Counts of requests and hits over an ROI are consequently different populations at its boundaries.

### Parameters used

| Parameter | Value per L1 controller | Meaning |
|---|---:|---|
| `enable_prefetch` | false in control, true in treatment | SLICC miss-observation gate |
| `num_streams` | 4 | Stream entries |
| `unit_filter` | 8 | Entries in **each** of the forward and backward unit filters |
| `nonunit_filter` | 8 | Entries used for non-unit stride detection |
| `train_misses` | 4 | Match threshold, with different comparison operators described above |
| `num_startup_pfs` | 1 | Startup requests per allocated stream, subject to page boundary. The C++ implementation asserts a maximum of eight. |
| `cross_page`, `page_shift` | false, 12 | Disallow prediction across a 4 KiB boundary |
| `block_size` | 64 B | Taken from the board’s cache line size |

Only the enable gate varies. The class named `Prefetcher` in the Ruby SimObject file is a deprecated alias. The separately implemented RubyPrefetcherProxy used by CHI is outside this MESI_Two_Level request path.

### Source trail

Paths below are relative to the pinned gem5 root. All implementation conclusions above come from these local files.

| Files | What to inspect |
|---|---|
| `src/python/gem5/components/cachehierarchies/ruby/mesi_two_level_cache_hierarchy.py`, `caches/mesi_two_level/l1_cache.py` under the same directory | Per-core controller creation, default disabled gate, RubyPrefetcher object and optional queue |
| `src/mem/ruby/structures/RubyPrefetcher.py`, `RubyPrefetcher.hh`, `RubyPrefetcher.cc`; `src/mem/ruby/common/Address.cc` | Parameters, stream/filter state, threshold operators, page blocking, next-line address arithmetic and scalar increments |
| `src/mem/ruby/protocol/MESI_Two_Level-L1cache.sm`, `MESI_Two_Level-L2cache.sm`, `MESI_Two_Level-dir.sm`, `MESI_Two_Level-msg.sm` | Observation points, optional-queue handling, coherent issue, PF transients, fills, ownership, directory memory requests and counter attribution |
| `src/mem/slicc/symbols/StateMachine.py`, `build/X86/mem/ruby/protocol/MESI_Two_Level/L1Cache_Controller.cc` | Controller binding in the generated X86 implementation, state/event counter construction and zero suppression |
| `src/mem/ruby/slicc_interface/RubyRequest.hh`, `src/mem/ruby/structures/CacheMemory.cc`, `src/mem/ruby/network/MessageBuffer.cc` | Fields constructed on enqueue, separate cache-memory counters and queue accounting |
| `src/mem/ruby/structures/RubyPrefetcherProxy.{hh,cc}`, `src/mem/ruby/protocol/chi/CHI-cache.sm` | Distinction between this predictor and the classic-prefetcher proxy |

## Runner and measurement changes

The normal runner now accepts `--ruby-prefetch`. With that flag it selects `mesi_two_level_se_ruby_prefetch.py` and records its filename and hash. The enabled file is the frozen board script with one additional assignment per controller after hierarchy construction. A regression test pins the disabled script’s digest and checks that deleting that single line recovers it byte for byte. This design retains independent verification of older measurements using their original script. The enabled script hash is `9d7feab93d26ed2557ae7c0ff9510fd81985f9291bf0c8c22e0c3cd3dec24c9b`.

Staging reads the selected script from the measurement metadata. Legacy records and direct benchmark launches default to the baseline. The flag selects a distinct default variant name, the runner guards filtered sweeps against mixing config hashes, and the verifier uses the measured profile for the separate correctness run. The checker reads both configuration dumps on both runs. The comparison utility verifies linked correctness evidence, compares inputs, gem5 identity and geometry, and checks the full measured configuration JSON after masking precisely the enable flags. Raw first-block statistics feed the comparison. Existing baseline exports retain their original statistics schema. [Runner](../run_experiment.sh) · [Treatment config](../mesi_two_level_se_ruby_prefetch.py) · [Verifier](../scripts/verify_calibration.py) · [Paired analysis](../scripts/compare_ruby_prefetch.py)

## Statistics and interpretation

The paired JSON contains the seven direct predictor counters summed over cores, successful coherent issue by type, valid-line displacements, baseline performance statistics, derived ratios and both measurement digests. The parser excludes the automatic exit dump. A missing required scalar or a missing state/event profile fails validation. Individual SLICC state/event bins suppress a zero count. Undefined ratios are JSON null.

| Observable | Extraction or formula | Interpretation |
|---|---|---|
| Miss observations, allocated streams | Direct `numMissObserved`, `numAllocatedStreams` | Calls to miss training and stream initialization. Miss observations cover selected L1I and L1D transitions. |
| Predictor requests | Direct `numPrefetchRequested` | Requests generated at startup or extension, before optional-queue filtering. |
| Coherent requests issued | Sum `L1Cache_Controller.{NP,I}.{PF_Load,PF_Ifetch,PF_Store}::total` by type | These six successful state/event bins correspond to the actions that send GETS, GET_INSTR and GETX. Summing every PF_Load or PF_Store event would include discarded requests. |
| Useful marked hits | Direct `numHits` | First-demand-hit callbacks on marked lines. Includes instructions and data. Can undercount useful fills on paths which omit marking. |
| Late/in-flight observations | Direct `numPartialHits` | A demand overlaps an outstanding prediction. No direct measure of latency saved. |
| Crossings and re-misses | Direct `numPagesCrossed`, `numMissedPrefetchedBlocks` | The default disables page crossing. The re-miss increment depends on issued/completed bitsets for which the inspected implementation has no update path. A zero provides no evidence of zero eviction or pollution. |
| Marked-hit accuracy proxy | `numHits / numPrefetchRequested` in ON | An ROI-level timely-use proxy. Late callbacks are separate. ROI boundaries, queue drops and incomplete marking preclude an exact lifetime accuracy for individual requests. |
| Net miss coverage | `(misses_OFF − misses_ON) / misses_OFF`, reported for L1I+D and L1D | A paired net reduction at the same input. Can be negative. Scheduling, instruction count and protocol attribution can change, so the result does not count specific demand misses prevented. Compare MPKI and instructions alongside it. |
| Potential pollution | Sum `{S,E,M}.PF_L1_Replacement::total` | A prefetch displaced a valid line in one of the two L1 arrays. The trace counters do not establish that a later demand needed the victim. Compare this proxy with demand MPKI, invalidations, forwards, outgoing traffic and ROI time. |
| Primary outcome | `ROI ticks_OFF / ROI ticks_ON` | Greater than one means less simulated time with prefetching. Treat host wall time and RSS as feasibility measurements. |

Two source details matter for interpretation. The legacy parser columns `L1D_prefetch_hits` and `L1D_prefetch_misses` map to controller-wide `numHits` and `numMissedPrefetchedBlocks`. The similarly named generic `CacheMemory` prefetch counters have no profiling calls in this protocol. L2 profiles ordinary coherence request transitions as “demand” hits/misses even when they originated from a predictor. The L1 enqueue action sets address, type and access mode and does not explicitly set the request’s Prefetch field. Use the PF issue transitions for attribution. In addition, the pinned PF_IS + Ifetch demand-merge transition profiles a data miss. This is another reason to report combined L1 and split L1D figures.

## Validation on small inputs

Implementation revision `7251a7b208e38bec7371e68f5f3858179b863722` was tested using the audited X86 executable. Each measured job used four cores, seed 5489, one host job, the baseline guest environment and one ROI followed by the exit dump. Each had a separate correctness run in the same prefetch mode. The final runs recorded this implementation commit. The launch status files identify the pre-existing, untracked `audit/` directory; no tracked implementation files were dirty. The ignored raw runs and exports live under `results/phase3-smoke/pinned-7251a7b/`. [Machine-readable smoke evidence](ruby-prefetch-smoke.json)

| Small input | OFF and ON correctness | ON requested / coherent / marked hits / partial | ON valid victims | Accuracy proxy | Combined L1 net coverage | OFF / ON ROI ticks | Speedup |
|---|---|---:|---:|---:|---:|---:|---:|
| FFT `-p4 -m10` | Both inverse/checksum tests passed | 175 / 168 / 112 / 22 | 76 | 64.0% | 4.32% | 111,591,297 / 112,329,225 | 0.9934× |
| PR `-g 8 -n 1` | Both residual verifiers passed | 264 / 204 / 146 / 0 | 150 | 55.3% | 4.90% | 638,110,251 / 637,052,976 | 1.0017× |

The disabled FFT reproduced the archived corrected preflight’s entire first-block digest with host counters removed, `1635562232455d3f8d57d19d1da6882ed45eda7b01a47944b2c80e478220c561`, and its full config.ini. The working-copy pilot and committed-code repeat agreed on all reported simulation counters in both modes. Both disabled jobs had zero on all seven predictor scalars. Both enabled jobs exercised all three coherent request types. FFT issued 82 GETS, 81 GET_INSTR and 5 GETX. Its ROI grew slightly even as L1 misses fell. FFT committed 349,452 instructions OFF and 352,357 ON. PR committed 543,558 in both modes. These cases establish functionality and counter visibility. S2 performance, useful-line lifetimes and causal pollution remain unmeasured.

All 43 repository tests passed, including six new regression tests covering frozen config identity, legacy metadata, runner selection, ROI aggregation of issue/victim counters, missing counters and undefined/signed ratios. An attempted PR/FFT pairing was rejected. All 154 original files under results/calibration in the audit inventory still match their recorded hashes. The S2 runner dry-run selected exactly the five accepted jobs.

## First controlled S2 experiments

| Workload | S2 guest input | Frozen raw OFF directory under `results/calibration/` |
|---|---|---|
| PR | `-g 16 -n 1` | `person1/cal-l1fix-round01-s2/gap_pr_c4` |
| FFT | `-p4 -m20` | `person1/cal-l1fix-round01-s2/splash4_FFT_c4` |
| OCEAN-CONT | `-p4 -n258` | `person1/cal-l1fix-round01-s2/splash4_OCEAN-CONT_c4` |
| BARNES | 6,144 bodies, generator seed 123, four workers, staged `barnes-6144.in` | `person1-extra/cal-l1fix-round01-s2/splash4_BARNES_c4` |
| LU-NOCONT | `-p4 -n640 -b16` | `person1-extra/cal-l1fix-round01-s2/splash4_LU-NOCONT_c4` |

For the first treatment, use the retained accepted OFF measurement for each job and run one default-parameter ON measurement on the same Person 1 host/build. This avoids consuming another control run just to start the comparison. Hold the four-core X86 timing board, 3 GHz nominal clock, 4 GiB memory, 64 B lines, corrected L1 index bit 6, two 256 KiB L2 banks at bit 7, benchmark binaries, guest environment, seed and measurement ROI fixed. The verifier uses diagnostic flags/binaries only for its separate run. Keep every export, raw config, stats file, input hash, verification log, launch status, host resource snapshot and no-prefetch denominator.

Use Bash from the repository root. The following block previews all five jobs and verifies local reference hashes without simulation.

```bash
set -euo pipefail
export GEM5_ROOT="$HOME/gem5"
export GEM5_BIN="$GEM5_ROOT/build/X86/gem5.opt"
test "$(git -C "$GEM5_ROOT" rev-parse HEAD)" = c8222cc67a399bfc01e8658dd14b30d5bfd634f9
printf '%s  %s\n' 1d5b2fce44217b9c7c6a6118a6275b0ba591b89d7fdcb3c4c0c279c272f44e8a "$GEM5_BIN" | sha256sum -c -
test "$(./scripts/tree_hash.sh "$GEM5_ROOT")" = $'tree_sha256 56a03a9961b9f08072b25768637502907977cd537dd614c95e351746e0c10546\nfiles 7542'
sha256sum -c "$HOME/roi-benchmarks.sha256"
python3 -m unittest discover -s tests
filter='^(pr|FFT|OCEAN-CONT|BARNES|LU-NOCONT)$'
base=results/phase3
variant=s2-on-r01
opts=(--conf experiments_sizing_s2.conf --cores 4 --seed 5489 --jobs 1 --host-rss
      --runner person1 --gem5-bin "$GEM5_BIN" --results "$base" --filter "$filter")
./run_experiment.sh "${opts[@]}" --variant "$variant" --ruby-prefetch --dry-run
```

When ready to measure, continue in that shell. Use a fresh variant for each repetition. The block reserves a new output directory, records the launch environment, runs only the ON cohort, verifies each workload and writes a pair JSON against its original control.

```bash
mkdir -p "$base"
mkdir "$base/$variant"
notes="$base/$variant/launch.txt"
{ git rev-parse HEAD; git status --porcelain; uname -a; free -k; cat /proc/self/cgroup
  grep -E '^(pswpin|pswpout|oom_kill) ' /proc/vmstat; } > "$notes"
./run_experiment.sh "${opts[@]}" --variant "$variant" --ruby-prefetch
grep -E '^(pswpin|pswpout|oom_kill) ' /proc/vmstat >> "$notes"

for job in gap_pr_c4 splash4_FFT_c4 splash4_OCEAN-CONT_c4 splash4_BARNES_c4 splash4_LU-NOCONT_c4; do
  owner=person1
  case "$job" in splash4_BARNES_c4|splash4_LU-NOCONT_c4) owner=person1-extra ;; esac
  off="results/calibration/$owner/cal-l1fix-round01-s2/$job"
  on="$base/$variant/$job"
  python3 scripts/verify_calibration.py "$on" --gem5-bin "$GEM5_BIN"
  python3 scripts/export_run.py "$on" --data "$base/exports"
  python3 scripts/compare_ruby_prefetch.py "$off" "$on" > "$on/paired.json"
done
```

Before a research claim, collect additional matched OFF/ON pairs with fresh variant IDs and alternate the order. For example, use the same runner options with `--variant s2-off-r02` for OFF and `--variant s2-on-r02 --ruby-prefetch` for ON, verify both, and pass their raw directories to the comparison utility. Record host isolation and the actual cgroup memory limit/usage where applicable. Check the fresh OFF against the frozen control and investigate any drift in configuration, ROI or instructions. Report individual paired times and variability per workload. A geometric mean should name exactly the included cohort. Retain BFS, RADIX and OCEAN-NOCONT for the eight-workload result once equivalent verified OFF/ON controls and the outstanding provenance records are available. Positive changes in smoke coverage or replacement pressure alone cannot establish S2 benefit.
