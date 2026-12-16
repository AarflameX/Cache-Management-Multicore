# Ruby baseline scaling across 2, 4, and 8 cores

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
`python3 scripts/render_report_baseline.py` (requires Matplotlib).
