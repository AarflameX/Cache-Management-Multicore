# Victim Buffer Design and Cost Modeling

## Proposed victim-buffer behavior

A private, fully associative buffer would retain recently evicted L1D lines under the same Ruby L1 controller. Admitting an evicted line would move its tag, data, and coherence state from L1D to the buffer while preserving the core’s ownership or sharer status in the inclusive shared L2. The buffer and L1D would hold at most one local data copy between them. A displaced buffer entry follows the coherence eviction path. The controller must preserve dirty data until the writeback completes or a racing coherence request takes responsibility for it. [Ruby MESI_Two_Level protocol](https://www.gem5.org/documentation/general_docs/ruby/MESI_Two_Level/)

![Proposed behavior for L1D eviction, demand lookup, and a remote request to the dirty owner](victim-buffer-flow.svg)

*Proposed victim-buffer behavior. The flow shows local admission and demand service alongside a remote request to a buffered owner. Victim-buffer hit rates and workload speedup remain unmeasured.*

On a later L1D miss, the controller would look up the line by its aligned physical tag. If found, it could move the line back into L1D, admitting any displaced L1D line into the buffer. The controller would serve the request once it has sufficient MESI permission. A buffered Shared line would still need a coherence upgrade for a store. A buffer miss would follow the regular Ruby request path through the address-selected L2 bank. [Ruby MESI_Two_Level protocol](https://www.gem5.org/documentation/general_docs/ruby/MESI_Two_Level/)

If core 0 holds the only current copy in the Modified state and core 1 requests it, the L2 must still route the request to core 0. For a forwarded read, core 0 would return the current data, update L2 as required for sharing, and downgrade its buffered copy. For a forwarded exclusive request, it would return the current data and invalidate the old copy as ownership passes to core 1. L2 back-invalidations would also have to find buffered lines. The L1 controller would have to serialize these events with a local refill or an in-flight writeback so it never loses the latest data or grants two cores write permission. [Ruby MESI_Two_Level protocol](https://www.gem5.org/documentation/general_docs/ruby/MESI_Two_Level/) · [gem5 L1 controller source](https://github.com/gem5/gem5/blob/stable/src/mem/ruby/protocol/MESI_Two_Level-L1cache.sm)

### Prior gem5 work

- Jouppi’s original victim cache retained evictions from a direct-mapped cache in a small fully associative store, then swapped a hit back into L1. The proposed lookup and refill follow that mechanism. A two-way L1D and an inclusive shared L2 change both the conflict pattern and the cost of a miss. [Jouppi, ISCA 1990](https://people.eecs.berkeley.edu/~kubitron/courses/cs152-F01/handouts/papers/p388-jouppi.pdf)
- ReViCe modeled fully associative L1D and L2 victim caches in gem5 with directory-based MESI. It retained data for speculative rollback and used CACTI to estimate array costs. Its placement and modeling are close precedents, while a demand-serving buffer requires its own Ruby transitions and performance evaluation. [Kim et al., SecDev 2020, Table III](https://people.tamu.edu/~abdullah.muzahid/files/ReViCe_SecDev20.pdf#page=6)
- Gerzhoy and Yeung used gem5’s Ruby GPU_VIPER protocol with an exclusive last-level victim cache for CPU and GPU L2s. That model removes hit lines from the LLC and sends their data to the requesting L2. The different protocol and placement leave the private-L1D coherence work in MESI_Two_Level unresolved. [Gerzhoy and Yeung, UMIACS 2021, §3.1](https://api.drum.lib.umd.edu/server/api/core/bitstreams/e88964f8-73db-42c8-aa24-90269e81cdcc/content#page=4)
- The public MESI_Two_Level patch by Anand-786 records evicted addresses in a process-wide list and map. Its hit check runs during demand-miss profiling and updates counters. It stores addresses alone and has no path to return a cache line, so its statistics describe address matches. The patch illustrates where to record evictions and demand misses. [Address-tracking patch](https://github.com/Anand-786/gem5-cache-optimization-strategy/commit/58b1e90c7952663eee8d76bb986081552f936cb5)

## Modeled hardware costs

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

## Ruby prefetcher storage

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
