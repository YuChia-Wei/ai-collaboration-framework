# Performance evidence

## Define the comparison before running

Write one question, such as “How long until the first useful result is
visible for a returning user with 20,000 records?” Specify the accepted
budget or mark the run exploratory. Verify that both paths return the same
required content and perform the required side effects. A different result,
cache policy, durability guarantee or disabled validation changes the work.

| Record | Examples |
| --- | --- |
| Subject | Revisions, build modes, dependency versions, process tree, environment, machine, storage and limits |
| Data | Generator revision, seed, size, skew, relation density, text sizes, invalid fraction and warm state |
| Workload | Operation mix, order, arrival model, concurrency, think time, duration, ramp, backpressure and timeouts |
| Measurement | Clock, resolution, sampling interval, process scope, start/end events, warm-up exclusion and raw sample location |
| Outcome | Attempts, completions, cancellations, errors, retries, output checks, throughput, distribution and cleanup |

Keep scripts, workload definitions, generation code and profiles versioned.
Generate bulk data in a bounded disposable space. Use the approved load
environment, quota, monitoring and abort conditions. A small concurrency
case checks correctness. Load characterizes the system under a stated mix.

## Divide the timeline

Record launch, readiness, first successful request and first usable display
as different events when applicable. A readiness response can precede data
availability. State whether startup includes opening the store or migration.
Separate first-run, cold-start and warmed samples. A fresh process can still
use cached files. State exactly what was reset between trials.

Pair comparable inputs. For example, alternate A then B and B then A across
rounds on the same machine, using equivalent fresh copies and recording
order. Keep all raw values, including outliers, and explain exclusions.
Compare paired differences and variability. Check actual delivered load and
queueing. A client waiting for one response before sending another can hide
demand during a stall.

## Report what the samples support

With sorted latencies 1 through 50 ms and nearest rank `ceil(p × n)`,
P50 is 25 ms, P95 is 48 ms and P99 is 50 ms, the maximum. State sample
count, estimator and uncertainty. This run gives little information about
a rare tail. Do not pool per-run percentiles as if they were raw requests.
A timeout is a separate outcome. Show failed or censored requests alongside
successful latency, with their denominator.

For memory, record the baseline, peak, steady state and post-workload
interval. Distinguish resident process memory, private memory, live managed
or heap data and cumulative allocations. State how shared pages, child
processes and caches were handled. Sparse sampling can miss peaks. A missing
counter stays unavailable. A single high reading does not prove a leak.

Keep the conclusion bounded to this measured artifact, workload, environment
and metric. Report correctness failures first. A faster startup says little
about steady throughput or interaction quality.
