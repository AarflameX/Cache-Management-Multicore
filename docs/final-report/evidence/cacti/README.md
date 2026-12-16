# Saved CACTI 6.5 inputs and outputs

Each directory contains the input configuration, text log, and CSV from one saved standalone CACTI run. The model was built from `ext/mcpat/cacti` in the gem5 v25.1.0.1 source tarball. The copies here normalize trailing whitespace. [Report tables and interpretation](../../victim-buffer.md#modeled-hardware-costs)

The CSV is the source for area and standby leakage. In the bundled CACTI code, `output_data_csv` in `io.cc` adds gate leakage to subthreshold leakage for the standby column. The text log records the input settings, CACTI version, and the fully associative mode for each victim-buffer run.

To reproduce the array models with the same CACTI build, pass each saved configuration to the standalone binary from a separate working directory. CACTI appends its CSV output to `out.csv` in the current directory.

```bash
cacti_src=/path/to/gem5-25.1.0.1/ext/mcpat/cacti
inputs="$PWD/docs/final-report/evidence/cacti"
work=$(mktemp -d)
mkdir "$work/build"
cp -a "$cacti_src/." "$work/build/"
CCACHE_DISABLE=1 make -C "$work/build" CXX=g++
for model in victim-16 victim-32 victim-64 prefetch-storage; do
    mkdir "$work/$model"
    (
        cd "$work/$model" &&
        "$work/build/cacti" -infile "$inputs/$model/$model.cfg" > cacti.log
    )
done
printf '%s\n' "$work"
```
