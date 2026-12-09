# EP02 - Chat + GitHub handoff (G04)

Scope: ChatGPT chat and GitHub only. No new render dispatched in G04.
Current render: run 48241882363, render commit 056014fb01738bf34f96dea5ee57075cbfe6e3f6. Five render jobs succeeded; 204 frames decoded at 540x960, 24 fps. ZIP CRC and full FFmpeg decode verified on 2026-12-09 by 08:08:25 UTC (15:08:25 ICT). Technical PASS; visual approval pending.

| Artifact ID | Clip | Frames |
|---|---|---:|
| 16256256733 | B01-0001 | 48 |
| 16256785535 | B01-0193 | 48 |
| 16254813631 | B09-0109 | 27 |
| 16256256742 | B09-0208 | 47 |
| 16255559166 | B10-0032 | 34 |

R4 retrieved archive and sampled frames delivered in chat. Reuse artifact IDs instead of dispatching duplicate render.

G04 watcher: 3287c2132eeed4fad4b3fa7a4fda0508b3fb4c5d. Tests: 39a1bd998661863c6e13eb595ee1f2515e6063e2. Six deterministic tests passed on exact bytes. Default interval now 60 seconds; report jobs and new artifacts per poll, paginate, check terminal state. Existing watcher invocation is for recovery assembly; it does not schedule the chat or download artifacts by itself. No unattended chat monitoring guarantee. Live validation on next relevant workflow.

Chat protocol:
1. Before unrelated work and on each continuation, fetch current run jobs and artifacts together.
2. Download only new/missing artifacts; verify archive CRC, exact frame range, resolution, full decode, record IDs and file hashes. Show actual outputs and distinguish technical from visual approval.
3. When jobs fail, inspect logs and preserve successful ranges. Do not retry an identical deterministic failure. G05 is the next task.
4. While a turn is active, recheck after meaningful independent work; do not busy-wait or report unchanged results as progress. Recheck before ending a turn when a run is active.
5. Chat cannot poll between inactive turns. Do not claim scheduled monitoring or guaranteed artifact pickup within 60 seconds.
6. Log verified UTC/ICT timestamps, distinguish wall time and runner time; usage unavailable unless measured.
7. Avoid unnecessary public uploads of assets; GitHub use must comply with service terms.

Checklist: G01-G03 PASS setup-only; G04 logic and actual retrieval PASS, live latency not yet measured; G05-G12 and T01-T06 pending. Keep prior checklist scope. Next: G05 targeted failure recovery, then G06 patch bundling. Do not start production rendering just to benchmark monitoring.
