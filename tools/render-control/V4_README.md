# Render Control V4 — Performance Profiler

Infrastructure-only continuation of Render Control V1–V3. No EP02 editing, no new Blender workloads, no paid runner. Profiler reads completed GitHub runs and their logs.

## Usage

```sh
python3 tools/render-control/profiler.py --repo 18032010thanh-stack/watermelon-zack-cloud --run RUN_ID --slow-setup 120 --out-dir reports
```

Direct mode requires Python 3, authenticated gh, and read access to Actions. The first historical audit (48264354286) failed because gh could not retrieve the old job logs from its runner. The working path uses selected timestamped events exported through the ChatGPT GitHub connector, with an explicit evidence manifest:

```sh
python3 tools/render-control/profiler.py --run 48236929989 --evidence tools/render-control/evidence/run-48236929989.json --out-dir reports
```

Exports JSON and Markdown, with one row per job. The saved manifests and part files are reusable; do not re-fetch the same historical logs unnecessarily. Connector export is not yet an automatic end-to-end workflow. Only trusted GitHub API endpoints are used; no raw logs or credentials are published. Do not dispatch a workload just to produce historical measurements.

## What is measured

- Observed log start/end; API queue timestamps if available.
- Setup boundary to render step; render step to upload step (includes startup and encode).
- First and last saved frame; pooled warm seconds/frame from successive saves, on matching frame sequences.
- Upload step to finalized artifact; artifact ID checked against run artifact metadata.
- Cache hits/misses; time from missing archive marker to checksum verification (not pure network download time).
- The last finishing render job, and its observed gap to the last non-slow render job. Default slow setup threshold is 120 seconds, selected as a diagnostic threshold, not a service guarantee.
- Sum of runner log spans vs elapsed log window. These are different quantities.

The parser currently recognizes the existing RC1 job and log formats; a different renderer needs explicit phase markers or a matching adapter. Missing logs/markers remain unknown and incomplete coverage is reported. It reads latest logical job records only, not compute from every retry. The observed tail is not a fully reconstructed dependency graph. Saved PNG log records are not decoded visual evidence. GitHub logs cannot measure ChatGPT token use, pickup latency or billing.

## Acceptance audit

Historical run R3 48236929989: expect 17 render jobs, 772 matching frame-save records, three slow setups, last finishing render job 148074268907, about 149 seconds after the last non-slow render job.

Historical R4 48241882363: expect five render jobs, 204 matching frame-save records, no setups exceeding 120 seconds.

Workflow .github/workflows/render-control-v4-audit.yml performs a read-only audit of these two runs, checks artifact references and missing data behavior, and publishes compact reports. The final audit reads saved connector evidence, not live historical logs. It does not create any video. Final PASS: run 48265004816, job 148168060543, 2026-12-09 08:52:23 UTC. Artifact 16264687146 contains the JSON and Markdown reports. Read-only evidence covered 24 non-skipped jobs, including 22 render jobs and 976 exact saved frame records. R3 observed log window 1904.277058 s; summed job log spans 23227.985130 s; setup 3305.510954 s; render+encode 19735.142917 s. Slow setup jobs: three, sum 2716.632196 s; last observed tail after the final non-slow render job 148.797668 s. R4 observed log window 1565.268858 s; summed job log spans 6184.579203 s; setup 300.753498 s; no setup exceeding 120 s. The two runs have different workloads; do not interpret this as a controlled performance comparison.

R3 pooled warm frame intervals: B01 19.839875 s, B09 32.242932 s, B10 19.079370 s. R4: B01 27.486681 s, B09 24.831755 s, B10 30.201010 s. Prefer matching range/settings/revision when predicting future render durations, not an unconditional beat average.

## Next task

Build a dry-run weighted scheduler using measured phase costs and comparable resolution/settings. Compare predicted makespan under the same parallelism and frame coverage. Do not claim forecasted speedup as an observed benchmark. Retain a single source of truth, reuse V1–V4 rather than rebuild tools. Notification delivery into an inactive chat is still not guaranteed.
