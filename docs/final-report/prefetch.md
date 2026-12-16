# Four-core Ruby stream prefetching

## Measured Ruby prefetch (S2)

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

## Provisional local comparisons

The saved Person 2 OFF/ON metadata match for workload arguments, benchmark binaries, guest inputs, four cores, ROI mode, seed and simulator build. The retained raw configuration dumps agree on effective L1 and L2 geometry. After normalizing the prefetch-enable flags, the saved configuration JSON is identical for each pair. All three OFF runs have passing correctness reports. The ON correctness reports are unavailable, so the comparisons remain provisional. [Published local benchmark results](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/aarnesh-benchmark-results-r01) · [Geometry checks](../../scripts/check_cache_indexing.py)

| Workload | Guest arguments | OFF ROI ticks | ON ROI ticks | Provisional speedup | L1D miss rate, OFF → ON | L1D MPKI, OFF → ON | ON marked hits |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GAP BFS | `-g 16 -n 1` | 2,837,188,305 | 2,283,451,596 | 1.2425× | 6.30% → 3.89% | 18.11 → 11.17 | 37,980 |
| SPLASH-4 RADIX | `-p4 -n4194304 -r1024` | 173,946,128,085 | 146,967,621,597 | 1.1836× | 10.89% → 9.06% | 48.66 → 40.42 | 1,821,381 |
| SPLASH-4 OCEAN-NOCONT | `-p4 -n258` | 241,105,073,580 | 187,496,735,913 | 1.2859× | 8.21% → 5.56% | 34.50 → 23.32 | 3,467,510 |

The local release exports provide marked hits. Predictor request, coherent issue, partial-hit and valid-displacement totals are unavailable in those exports and appear as blank cells in the [evidence CSV](prefetch-evidence.csv). BARNES has no reported paired speedup because its OFF measurement came from Person 1's X86 build and its ON measurement came from Person 2's ALL build. The latter also lacks a linked correctness report. [Published S2 results](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/s2-experimental-results-r01) · [Published local benchmark results](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/aarnesh-benchmark-results-r01)

### Host wall time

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

### Source records

- The S2 release contains the OFF JSON exports in `person1-cal-l1fix-round01-s2.tar.gz` (PR, FFT and OCEAN-CONT) and `person1-extra-cal-l1fix-round01-s2.tar.gz` (LU-NOCONT and the unmatched BARNES control). The ON archive `person1-s2-on-r01.tar.gz` contains `s2-on-r01/<job>/paired.json`, `stats.txt` and `exports/s2-on-r01/<job>.json`. The saved OFF/ON exports carry the L1D/L2 miss rates and host timings. [S2 Experimental Results, Round 01](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/s2-experimental-results-r01)
- The local release contains `aarnesh-benchmark-results-r01.tar.gz` with `cal-l1fix-round01-s2/<job>.json` and `s2-on-r01/<job>.json` for the provisional comparisons. The accompanying retained local configuration dumps are under `results/calibration/person2/cal-l1fix-round01-s2/` and `results/phase3/s2-on-r01/`. [Aarnesh benchmark results, Round 01](https://github.com/AarflameX/Cache-Management-Multicore/releases/tag/aarnesh-benchmark-results-r01)
