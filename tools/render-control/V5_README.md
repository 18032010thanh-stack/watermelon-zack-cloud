# Render Control V5 - Smart Scheduler

Infrastructure only. No Blender or video workload is dispatched. V5 is a dry-run planner, not a change to the production renderer or shard matrix.

## Usage

```sh
python3 tools/render-control/test_scheduler.py
python3 tools/render-control/scheduler.py --evidence tools/render-control/evidence/run-48236929989.json --slots 20 --extra-jobs 3 --output reports/r3-schedule.json
```

Uses V4's saved connector evidence. Requires exact nonoverlapping frame coverage, one verified resolution, complete successful source jobs, and at least two frame saves per source shard. The first frame of each source shard is estimated from its measured warm intervals. Uses measured subsequent frame-save intervals, median per-beat non-setup overhead, and a common setup scenario. No missing marker, gap, mixed resolution or incomplete coverage is silently filled.

The model optimizes the largest predicted shard duration for a fixed count of contiguous jobs in one parallel wave. It searches the feasible maximum cost, partitions contiguous frame regions and preserves each requested frame exactly once. It does not combine different beats, bridge gaps, or alter scene settings. It rejects a requested slot count smaller than the original shard count; multiwave scheduling is not yet implemented.

## Verified audit

- Source: historical R3 run 48236929989, commit 778674a76aaaa4124ee2437c571d03096d4d15d4; 772 frames, 17 source jobs, 755 measured intervals and 17 first-frame proxies, 540x960.
- Same normalized setup scenario: 37.877286 seconds (median of 14 healthy R3 setups, excluding setups above 120 seconds).
- Original 17 jobs: 1764.193241 seconds predicted max shard; 20542.504963 cumulative job seconds.
- Weighted 17 jobs: 1291.944592 seconds predicted max shard; 20756.534718 cumulative job seconds. Predicted saving 472.248649 seconds (26.7685%); extra cumulative job time 214.029755 seconds.
- Weighted 20 jobs: 1097.749794 seconds predicted max shard; 21228.256774 cumulative job seconds. Predicted saving 666.443447 seconds (37.7761%); extra cumulative job time 685.751811 seconds.
- R4 run 48241882363: 204 frames, five disconnected regions and five source jobs. With five jobs, the partition is unchanged and predicted saving is zero.
- Audit run https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48266032551 ; job 148171586401 succeeded, five tests passed at 2026-12-09 08:58:48 UTC.
- Reports artifact https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48266032551/artifacts/16264533525 ; SHA256 914af9a5c4d4126f9c9c796769107c20b4280fafeeccf1f69c156e6d2a26bd8d.

## Decision and limitations

Prefer the same-count plan initially. Consider extra slots only when latency is important, capacity and permitted use are verified, and the user accepts the extra runner consumption. These are predictions derived from the same historical trace, not an independent render benchmark. They assume all shards can start together; exclude queueing, common prepare and assembly, and ChatGPT pickup latency. Prior slow-download incidents are not counted as scheduler savings. Repartitioning changes the number of startups per beat, which can increase aggregate runner time even at the same job count. New scenes, different revisions, assets or resolutions require matching evidence. Do not compare forecasts directly with observed wall time. No production integration is enabled.

Next: investigate supported event delivery into an inactive ChatGPT conversation. V2 issue notifications already work; do not invent a chat wake-up capability, deploy an unnecessary server, create a recurring polling task, or run another video just to test it. Keep the no-video-production scope.
