# Multicore cache management study

All 20 workloads in the archived Ruby baseline completed the region of interest
faster at eight cores than at two. The four matched four-core S2 prefetch pairs
ranged from 0.9985× to 1.5609×. The victim-buffer design defines how Ruby would
retain and serve private L1D evictions, and the CACTI estimates quantify the cost
of increasing capacity from 16 to 64 entries per core.

[Project objectives slide (.pptx)](objective-slide.pptx). The editable slide
recreates the four-card layout from the available screenshot.

## Ruby baseline scaling across 2, 4, and 8 cores

**Measured Ruby baseline (archived, pre-fix).** The archive covers 20 SPLASH-4
and GAP workloads at each core count. Runs used gem5 X86 Timing CPUs at 3 GHz
in syscall-emulation mode and Ruby `MESI_Two_Level` coherence. The nominal
hierarchy had private 32 KiB, two-way L1I and L1D caches, 64 B cache lines,
and two shared 256 KiB, eight-way L2 banks (512 KiB total) at each core count.
The archive predates the private L1 indexing fix, so its measurements reflect
the earlier mapping of addresses to L1 sets. The four-core S2 prefetch experiment uses
its own OFF baseline. [Archived measurements](../../data/baseline_summary.csv) ·
[Archived simulation configuration](https://github.com/AarflameX/Cache-Management-Multicore/blob/0864d9b9bab170e86a635d1c8ad8bef7b8481419/mesi_two_level_se_multi.py) ·
[L1 indexing fix](https://github.com/AarflameX/Cache-Management-Multicore/commit/ca91180e56c85fb563e9933728b535593d874848)

The region of interest (ROI) is the benchmark's instrumented interval between
the statistics reset and dump. The archive uses the first ROI dump for each
ordinary run and aggregates the first three frame dumps for VOLREND and
VOLREND-NPL. The automatic exit dump is excluded. Simulated elapsed time
comes from `simSeconds`, expressed in milliseconds below. Host wall time is a
separate `wall_seconds` field in the archive and is excluded from speedup.
L1D and L2 demand miss rates divide aggregate demand misses by aggregate demand
accesses across private L1Ds or shared L2 banks, respectively.
[ROI parser](../../parse_stats.py) · [ROI and runner documentation](../../README.md#running-experiments)

![Four panels show ROI speedup relative to two cores, L1D and L2 demand miss rates, and L1 invalidations per 1,000 instructions for six representative GAP and SPLASH-4 workloads.](baseline-scaling.png)

*Measured Ruby baseline (archived, pre-fix).* Speedup at a given core count is
the workload's two-core `simSeconds` divided by its `simSeconds` at that core
count. The dotted ideal line gives 1×, 2×, and 4× at two, four, and eight cores.
The [supporting table](baseline-table.md) covers all 60 measurements, including
coherence statistics for workloads outside the figure.

- **ROI scaling.** All 20 archived workloads completed the ROI faster at eight
  cores than at two. GAP spans a wide range. PR goes from 38.803 to 8.055 ms
  (4.82×), BFS from 1.564 to 0.498 ms (3.14×), and SSSP from 11.958 to
  8.333 ms (1.44×). PR exceeds the ideal 4× line for this observation and its
  L1D miss rate stays near 46%. SPLASH-4 FFT reaches 3.68×, OCEAN-CONT 3.43×,
  and RADIX 2.49×. The saved counters leave the precise causes of these
  scaling differences open.
- **Cache behavior.** OCEAN-CONT's L1D miss rate falls from 43.81% to 37.41%
  as its L2 miss rate rises from 2.57% to 3.51%. RADIX shows the same
  directions with a larger L2 change, from 14.36% to 21.84%. FFT's L2 miss
  rate falls from 17.07% to 14.72%. Each rate uses accesses at that cache level
  as its denominator.
- **Coherence.** Incoming L1 invalidation events per 1,000 committed ROI
  instructions rise from two to eight cores for every workload. SSSP rises
  from 0.576 to 4.443, and its forwarded requests rise from 0.706 to 3.133
  per 1,000 instructions. Its outgoing messages fall from 437.415 to 415.144
  per 1,000 instructions. The supporting table also reports upgrades (stores
  to Shared lines), forwarded shared and exclusive requests, and total L1
  request, response, and unblock messages. These counters cover whole L1
  controllers, including instruction traffic. An invalidation event counts
  delivery to the controller and may arrive when the line is already absent.
  [Coherence counter mapping](../stats_mapping.md)

Regenerate the table and plot from the archived CSV with
`python3 scripts/render_report_baseline.py` (requires Matplotlib 3.7 or later).
[Matplotlib release notes](https://matplotlib.org/3.7.5/users/prev_whats_new/whats_new_3.7.0.html#figure-legends-can-be-placed-outside-figures-using-constrained-layout)

## Four-core Ruby stream prefetching

### Measured Ruby prefetch (S2)

The four published S2 comparisons use gem5 X86 timing cores at a nominal 3 GHz, Ruby `MESI_Two_Level`, and 4 GiB of memory. Each core has 32 KiB two-way L1 instruction and data caches with corrected index bit 6. Two shared 256 KiB, eight-way L2 banks use index bit 7, with 64-byte lines throughout. The ON run enables the built-in stream prefetcher on all four L1 controllers. The paired records document matched inputs, benchmark binaries and simulator build, and link to passing correctness evidence for both modes. Each workload has one OFF/ON pair. [Published S2 results](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/s2-experimental-results-r01) · [Ruby prefetch configuration and counter definitions](../RUBY_PREFETCH.md)

The region of interest (ROI) is the benchmark kernel between the guest statistics reset and dump. These workloads have one ROI statistics block followed by an automatic exit dump. Timing and counters use the first block. Speedup equals **OFF ROI ticks ÷ ON ROI ticks** for the same workload, with 1.0× indicating equal simulated time. The saved data use 10¹² gem5 ticks per simulated second. Miss rate is misses divided by accesses, summed across the relevant caches before division. MPKI is misses per thousand committed instructions, summed across cores. [ROI parser](../../parse_stats.py) · [Exact inputs and derived metrics](prefetch-evidence.csv)

![Dot plot of four measured workload speedups against a 1.0× reference. GAP PR and FFT show modest gains, LU-NOCONT is slightly below 1.0×, and OCEAN-CONT reaches 1.5609×.](prefetch-speedup.png)

*Measured Ruby prefetch (S2). Positions use the exact tick ratios shown below. Each point represents one pair.*

| Workload | Guest arguments | OFF ROI ticks | ON ROI ticks | Speedup | L1D miss rate, OFF → ON | L1D MPKI, OFF → ON | L2 miss rate, OFF → ON |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GAP PR | `-g 16 -n 1` | 61,981,194,429 | 60,117,823,332 | 1.0310× | 37.11% → 36.63% | 150.27 → 148.30 | 10.04% → 9.87% |
| SPLASH-4 FFT | `-p4 -m20` | 180,148,124,880 | 173,214,073,206 | 1.0400× | 3.62% → 2.86% | 11.68 → 9.19 | 42.27% → 42.27% |
| SPLASH-4 LU-NOCONT | `-p4 -n640 -b16` | 262,320,072,678 | 262,720,406,610 | 0.9985× | 3.76% → 3.84% | 16.60 → 16.95 | 47.83% → 47.86% |
| SPLASH-4 OCEAN-CONT | `-p4 -n258` | 225,714,177,216 | 144,606,975,273 | 1.5609× | 8.94% → 5.15% | 38.74 → 22.35 | 66.07% → 67.22% |

| Workload | ON predictor requests | ON coherent issues | ON marked hits | ON partial hits | ON valid L1 displacements |
| --- | ---: | ---: | ---: | ---: | ---: |
| GAP PR | 260,812 | 254,877 | 195,171 | 7,439 | 253,373 |
| SPLASH-4 FFT | 1,254,510 | 1,236,260 | 1,201,359 | 27,220 | 1,223,243 |
| SPLASH-4 LU-NOCONT | 788 | 730 | 503 | 126 | 6 |
| SPLASH-4 OCEAN-CONT | 6,141,681 | 6,038,394 | 4,682,708 | 1,242,629 | 5,853,776 |

Predictor requests precede optional-queue filtering. Coherent issues count the requests that send GETS, GET_INSTR or GETX. Marked hits and partial hits are controller-wide callbacks across instruction and data accesses, with partial hits indicating an overlap with an in-flight prediction. The statistics reset preserves cache and predictor state, so requests and callbacks can straddle ROI boundaries. A valid L1 displacement records an eviction caused by a prefetch. Whether a later demand needed that line is unavailable. L2 miss rates include ordinary coherence transitions originating from prefetches, so they describe aggregate L2 behavior. [Ruby counter definitions](../RUBY_PREFETCH.md)

- **PR** gained 3.10% in speedup relative to 1.0×. Instructions were identical and L1D MPKI fell by 1.97. The 195,171 marked hits and slightly lower L2 MPKI (15.09 → 14.90) accompany a modest reduction in data-cache miss pressure.
- **FFT** gained 4.00%. L1D MPKI fell by about 21%, with 1.20 million marked hits and almost all coherent prefetch issues coming from data loads. L2 MPKI stayed close to 4.95, consistent with a benefit concentrated in the private caches.
- **LU-NOCONT** was slightly slower in this pair, at 0.9985×. L1D MPKI rose from 16.60 to 16.95 and L1 invalidations rose from 5.29 million to 5.43 million. Only 27 of 730 coherent issues were data-load prefetches and the other 703 were instruction fetches. The data-prefetch activity was sparse, and a single pair leaves the small timing difference and its cause uncertain.
- **OCEAN-CONT** had the largest gain, with about 36% less simulated ROI time and 42% lower L1D MPKI. It recorded 4.68 million marked hits, 1.24 million partial hits and 6.04 million coherent issues while L2 MPKI increased from 25.70 to 26.04. The measurements are consistent with prefetching moving many L1 fills ahead of demand while sustaining substantial L2 and coherence activity.

### Provisional local comparisons

The saved Person 2 OFF/ON metadata match for workload arguments, benchmark binaries, guest inputs, four cores, ROI mode, seed and simulator build. The retained raw configuration dumps agree on effective L1 and L2 geometry. After normalizing the prefetch-enable flags, the saved configuration JSON is identical for each pair. All three OFF runs have passing correctness reports. The ON correctness reports are unavailable, so the comparisons remain provisional. [Published local benchmark results](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/aarnesh-benchmark-results-r01) · [Geometry checks](../../scripts/check_cache_indexing.py)

| Workload | Guest arguments | OFF ROI ticks | ON ROI ticks | Provisional speedup | L1D miss rate, OFF → ON | L1D MPKI, OFF → ON |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GAP BFS | `-g 16 -n 1` | 2,837,188,305 | 2,283,451,596 | 1.2425× | 6.30% → 3.89% | 18.11 → 11.17 |
| SPLASH-4 RADIX | `-p4 -n4194304 -r1024` | 173,946,128,085 | 146,967,621,597 | 1.1836× | 10.89% → 9.06% | 48.66 → 40.42 |
| SPLASH-4 OCEAN-NOCONT | `-p4 -n258` | 241,105,073,580 | 187,496,735,913 | 1.2859× | 8.21% → 5.56% | 34.50 → 23.32 |

| Workload | ON predictor requests | ON coherent issues | ON marked hits | ON partial hits | ON valid L1 displacements |
| --- | ---: | ---: | ---: | ---: | ---: |
| GAP BFS | 43,075 | 42,913 | 37,980 | 3,134 | 41,738 |
| SPLASH-4 RADIX | 1,943,190 | 1,943,080 | 1,821,381 | 120,726 | 1,925,911 |
| SPLASH-4 OCEAN-NOCONT | 4,369,176 | 4,360,578 | 3,467,510 | 499,702 | 4,270,494 |

*Provisional local comparisons.* The ON counters come from the first ROI block in each retained `results/phase3/s2-on-r01/<job>/stats.txt`. Marked hits also agree with the published local exports. [Exact inputs and derived metrics](prefetch-evidence.csv) · [ROI parser](../../parse_stats.py)

BARNES has no reported paired speedup because its OFF measurement came from Person 1's X86 build and its ON measurement came from Person 2's ALL build. The latter also lacks a linked correctness report. [Published S2 results](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/s2-experimental-results-r01) · [Published local benchmark results](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/aarnesh-benchmark-results-r01)

#### Host wall time

These elapsed times describe the simulator jobs on their hosts, in seconds rounded to the nearest second. The simulated speedups use ROI ticks.

| Evidence | Workload | OFF host s | ON host s |
| --- | --- | ---: | ---: |
| Measured Ruby prefetch (S2) | GAP PR | 3,907 | 3,194 |
| Measured Ruby prefetch (S2) | SPLASH-4 FFT | 2,607 | 2,143 |
| Measured Ruby prefetch (S2) | SPLASH-4 LU-NOCONT | 3,615 | 2,412 |
| Measured Ruby prefetch (S2) | SPLASH-4 OCEAN-CONT | 2,203 | 1,621 |
| Provisional local comparisons | GAP BFS | 2,920 | 2,899 |
| Provisional local comparisons | SPLASH-4 RADIX | 3,140 | 3,305 |
| Provisional local comparisons | SPLASH-4 OCEAN-NOCONT | 2,100 | 2,067 |

#### Source records

- The S2 release contains the OFF JSON exports in `person1-cal-l1fix-round01-s2.tar.gz` (PR, FFT and OCEAN-CONT) and `person1-extra-cal-l1fix-round01-s2.tar.gz` (LU-NOCONT and the unmatched BARNES control). The ON archive `person1-s2-on-r01.tar.gz` contains `s2-on-r01/<job>/paired.json`, `stats.txt` and `exports/s2-on-r01/<job>.json`. The saved OFF/ON exports carry the L1D/L2 miss rates and host timings. [S2 Experimental Results, Round 01](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/s2-experimental-results-r01)
- The local release contains `aarnesh-benchmark-results-r01.tar.gz` with `cal-l1fix-round01-s2/<job>.json` and `s2-on-r01/<job>.json` for the provisional comparisons. The retained local configuration dumps are under `results/calibration/person2/cal-l1fix-round01-s2/` and `results/phase3/s2-on-r01/`. The latter also holds the ON statistics dumps. [Aarnesh benchmark results, Round 01](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/aarnesh-benchmark-results-r01)

## Victim Buffer Design and Cost Modeling

### Proposed victim-buffer behavior

A private, fully associative buffer would retain recently evicted L1D lines under the same Ruby L1 controller. Admitting an evicted line would move its tag, data, and coherence state from L1D to the buffer while preserving the core’s ownership or sharer status in the inclusive shared L2. The buffer and L1D would hold at most one local data copy between them. A displaced buffer entry follows the coherence eviction path. The controller must preserve dirty data until the writeback completes or a racing coherence request takes responsibility for it. [Ruby MESI_Two_Level protocol](https://www.gem5.org/documentation/general_docs/ruby/MESI_Two_Level/)

![Proposed behavior for L1D eviction, demand lookup, and a remote request to the dirty owner](victim-buffer-flow.svg)

*Proposed victim-buffer behavior. The flow shows local admission and demand service alongside a remote request to a buffered owner. Victim-buffer hit rates and workload speedup remain unmeasured.*

On a later L1D miss, the controller would look up the line by its aligned physical tag. If found, it could move the line back into L1D, admitting any displaced L1D line into the buffer. The controller would serve the request once it has sufficient MESI permission. A buffered Shared line would still need a coherence upgrade for a store. A buffer miss would follow the regular Ruby request path through the address-selected L2 bank. [Ruby MESI_Two_Level protocol](https://www.gem5.org/documentation/general_docs/ruby/MESI_Two_Level/)

If core 0 holds the only current copy in the Modified state and core 1 requests it, the L2 must still route the request to core 0. For a forwarded read, core 0 would return the current data, update L2 as required for sharing, and downgrade its buffered copy. For a forwarded exclusive request, it would return the current data and invalidate the old copy as ownership passes to core 1. L2 back-invalidations would also have to find buffered lines. The L1 controller would have to serialize these events with a local refill or an in-flight writeback so it never loses the latest data or grants two cores write permission. [Ruby MESI_Two_Level protocol](https://www.gem5.org/documentation/general_docs/ruby/MESI_Two_Level/) · [gem5 L1 controller source](https://github.com/gem5/gem5/blob/stable/src/mem/ruby/protocol/MESI_Two_Level-L1cache.sm)

#### Prior gem5 work

- Jouppi’s original victim cache retained evictions from a direct-mapped cache in a small fully associative store, then swapped a hit back into L1. The proposed lookup and refill follow that mechanism. A two-way L1D and an inclusive shared L2 change both the conflict pattern and the cost of a miss. [Jouppi, ISCA 1990](https://people.eecs.berkeley.edu/~kubitron/courses/cs152-F01/handouts/papers/p388-jouppi.pdf)
- ReViCe modeled fully associative L1D and L2 victim caches in gem5 with directory-based MESI. It retained data for speculative rollback and used CACTI to estimate array costs. Its placement and modeling are close precedents, while a demand-serving buffer requires its own Ruby transitions and performance evaluation. [Kim et al., SecDev 2020, Table III](https://people.tamu.edu/~abdullah.muzahid/files/ReViCe_SecDev20.pdf#page=6)
- Gerzhoy and Yeung used gem5’s Ruby GPU_VIPER protocol with an exclusive last-level victim cache for CPU and GPU L2s. That model removes hit lines from the LLC and sends their data to the requesting L2. The different protocol and placement leave the private-L1D coherence work in MESI_Two_Level unresolved. [Gerzhoy and Yeung, UMIACS 2021, §3.1](https://api.drum.lib.umd.edu/server/api/core/bitstreams/e88964f8-73db-42c8-aa24-90269e81cdcc/content#page=4)
- The public MESI_Two_Level patch by Anand-786 records evicted addresses in a process-wide list and map. Its hit check runs during demand-miss profiling and updates counters. It stores addresses alone and has no path to return a cache line, so its statistics describe address matches. The patch illustrates where to record evictions and demand misses. [Address-tracking patch](https://github.com/Anand-786/gem5-cache-optimization-strategy/commit/58b1e90c7952663eee8d76bb986081552f936cb5)

### Modeled hardware costs

The saved sweep used CACTI 6.5 from the gem5 v25.1.0.1 tarball at **22 nm and 360 K**. Each victim-buffer model represents one fully associative, single-bank array per core with 64-byte data lines, a 58-bit tag under a 64-bit byte-address assumption, a 512-bit data port, one search port, and one read/write port. The runs use uniform cache access, high-performance cells and peripherals, normal access mode, no ECC, and CACTI’s ED² objective. Custom coherence and replacement logic, arbitration, and integration wiring are outside the array model. [16-entry configuration and output](evidence/cacti/victim-16/) · [32-entry configuration and output](evidence/cacti/victim-32/) · [64-entry configuration and output](evidence/cacti/victim-64/) · [CACTI](https://github.com/HewlettPackard/cacti)

| Entries per core | Data per core | Access (ns) | Cycle (ns) | Search (pJ) | Read (pJ) | Write (pJ) | Area/core (mm²) | Area/4 cores (mm²) | Leakage/core (mW) | Leakage/4 cores (mW) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 1 KiB | 0.188587 | 0.344538 | 1.818 | 1.291 | 1.592 | 0.024279 | 0.097118 | 1.061 | 4.243 |
| 32 | 2 KiB | 0.195821 | 0.351719 | 2.643 | 1.809 | 2.580 | 0.026062 | 0.104248 | 1.680 | 6.719 |
| 64 | 4 KiB | 0.207473 | 0.360471 | 4.290 | 2.854 | 4.564 | 0.029836 | 0.119342 | 2.998 | 11.990 |

*Modeled hardware costs. Access time, random cycle time, and energy per operation describe one instance. Leakage is CACTI’s standby field, including gate leakage. Per-core leakage equals per-bank leakage for these single-bank models. Four-core values multiply unrounded per-instance area and leakage by four. The energy columns multiply the saved nJ values by 1,000 to give pJ.*

| Entries per core | Δ access (ns) | Δ cycle (ns) | Δ energy/search (pJ) | Δ area/core (mm²) | Δ leakage/core (mW) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | +0.007234 (+3.8%) | +0.007181 (+2.1%) | +0.825 (+45.4%) | +0.001783 (+7.3%) | +0.619 (+58.3%) |
| 64 | +0.018886 (+10.0%) | +0.015933 (+4.6%) | +2.472 (+136.0%) | +0.005556 (+22.9%) | +1.937 (+182.6%) |

*Increments use the 16-entry array as the reference and are calculated before rounding.*

The 64-entry array quadruples capacity for 22.9% more area, with roughly 2.36× the modeled search energy and 2.83× the modeled standby leakage. With a recency-based policy, more entries could help when a core revisits a line after enough intervening buffer admissions to displace it from the smaller model, while the larger model still holds it and coherence has preserved it. Shorter reuse distances could be served by 16 entries. Streaming accesses, longer reuse distances, or coherence invalidations before reuse would yield little additional retention benefit. Comparing those possibilities requires demand-hit, traffic, and ROI measurements, including any extra lookup latency on a miss.

### Ruby prefetcher storage

The predictor-field budget assumes a 64-bit address and recency count, 32-bit stride and training hit counters, two bits to encode instruction fetch, load, or store, and one bit for stream validity. The two in-flight masks contain eight bits each. The default stream count is four, and the forward, backward, and non-unit-stride filters have eight entries each. [Ruby prefetch design and parameter values](../RUBY_PREFETCH.md#parameters-used) · [RubyPrefetcher field definitions](https://github.com/gem5/gem5/blob/stable/src/mem/ruby/structures/RubyPrefetcher.hh)

| Structure per Ruby L1 controller | Entries | Bits per entry | Total bits |
| --- | ---: | ---: | ---: |
| Stream table | 4 | 64 + 32 + 64 + 1 + 2 + 8 + 8 = 179 | 716 |
| Forward and backward unit-stride filters | 8 each | 64 + 32 = 96 | 1,536 |
| Non-unit-stride filter | 8 | 64 + 32 + 32 = 128 | 1,024 |
| **Total** | | | **3,276** |

The 3,276 bits round up to **410 bytes** per controller. The separate **512-byte SRAM proxy** packs the fields into 32 rows of 128 bits and uses one 128-bit read/write port. The proxy shares the 22 nm and 360 K CACTI assumptions above. Its dynamic energies apply to individual SRAM reads and writes. An actual prediction can touch multiple fields, and associative matching, queue and predictor control, cache-line prefetch marks, and prefetch traffic fall outside the estimate. [Prefetch storage configuration and output](evidence/cacti/prefetch-storage/)

| Storage proxy | Access (ns) | Cycle (ns) | Read (pJ) | Write (pJ) | Area/controller (mm²) | Area/4 controllers (mm²) | Leakage/controller (mW) | Leakage/4 controllers (mW) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 512 B SRAM | 0.065397 | 0.057172 | 0.540 | 0.714 | 0.000919 | 0.003678 | 0.211 | 0.844 |

*Modeled hardware costs for predictor storage. Standby leakage and area use the same four-instance calculation as the victim-buffer models.*

## Limitations

- **Measured Ruby baseline (archived, pre-fix).** The archived core-count runs
  characterize the earlier Ruby L1 set mapping. The corrected S2 OFF runs
  provide the control for their paired S2 ON runs. Host job time and simulated
  ROI time serve separate purposes.
- **Measured Ruby prefetch (S2).** Each published workload has a single four-core
  OFF/ON pair. The counters describe behavior during those runs. Run-to-run
  variability, confidence intervals, and prefetch scaling across core counts
  remain unmeasured.
- **Provisional local comparisons.** The local BFS, RADIX, and OCEAN-NOCONT pairs
  have matching saved workload settings and effective cache geometry. ON
  correctness evidence is unavailable. BARNES has split build and contributor
  provenance, leaving no comparable pair in the saved results.
- **Proposed victim-buffer behavior and modeled hardware costs.** The proposed
  Ruby data path has no workload measurements or protocol validation. The CACTI
  outputs characterize individual arrays and the separate predictor-storage
  proxy under their stated assumptions. Victim hit rate, victim-buffer or
  combined speedup, and chip-wide power remain unmeasured.

## Saved-evidence checks

The report uses the archived baseline CSV, the S2 and local release records,
and the saved CACTI outputs. The checks compare the baseline table and six
plotted workload series against the archive, reconstruct each prefetch speedup
from the saved ROI ticks, inspect the paired metadata and plotted points, and
recompute area, leakage, energy conversions, and capacity deltas from CACTI.
ROI parser fixtures exercise exit-dump exclusion and cache-stat aggregation.
[Baseline archive](../../data/baseline_summary.csv) ·
[S2 release](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/s2-experimental-results-r01) ·
[Local release](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/aarnesh-benchmark-results-r01) ·
[Saved CACTI configurations and runs](evidence/cacti/) ·
[ROI parser tests](../../tests/test_parse_stats.py)
