# Render Control V10 — verified runtime cache

Scope: infrastructure/dependency CI only. Do not render media, load the EP02 city, modify scene code, or dispatch production. The existing setup.sh and production workflow are unchanged.

The audit executes the exact runtime portion of rc1-ep02/setup.sh (blob 04515da6ef97bf946157c54aa05ee8c114f4c4d3). It checks the upstream archive SHA256 8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09, extracts it, and launches blender --version only. No additional renderer or dependency mirror is introduced.

The first workflow run explicitly seeds one isolated Linux x64 cache key, after verifying the runner had no local archive and the exact key missed. The second workflow run requests restore of that same key on the same branch with a clean runner. It must get an exact cache hit and verify the digest and Blender 5.0.1. The second request uses a deliberately nonexistent backup artifact ID, 1; the warm path must not attempt any artifact or mirror download. Restore and runtime durations are measured separately; compare their sum, not just runtime after cache restore. Cache save overhead is measured separately. No archive is uploaded as an additional workflow artifact.

The audit is triggered only by the two explicit V10 infrastructure paths on render-control-v10. Seed and restore requests are intentionally separate; do not continuously refresh or repeatedly dispatch this audit. A save step may log a warning without creating an entry; only the second independent run can establish cross-run cache success. Test cache keys are scoped to this branch and not directly shared with production sibling branches. Use GitHub's ordinary dependency cache for legitimate workflow dependencies, not long-term artifact hosting. Cache retention/eviction can remove even a verified entry. No secrets in the cache; verify bytes before extracting. Cache corrupt/unavailable => bounded original setup fallback, not a new unverified runtime.

## Existing fallback evidence (do not repeat)

Historical run 48254702401, job 148133421076, same setup.sh blob: nonexistent artifact ID 1 returned HTTP 404; first official mirror hit 60s timeout; second official endpoint succeeded in about 1s. Blender ready after 71s in the runtime section; full measured test setup 96s. Blender 5.0.1 reported. This tested unavailability, not literal expiration of an existing artifact. The actual backup artifact 16258450948 was available at V10 start, expires 2026-12-10T07:03:53Z (14:03:53 ICT). The fallback is bounded, not guaranteed to succeed when all sources fail. No reason to rerun the cold failure case merely to reproduce it.

Reference: https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching

## V10 evidence

Seed commit 3ec05467fe2450e25c99a2c47e1090129d331fef. Record actual restore results after both runs. Do not claim a production cache hit, billing reduction, or total setup improvement from a runtime-only audit. City archive, checkout, apt packages, encoding and render remain outside this test.

## Seed evidence and deployment decision

Seed run 48274481057, job 148200541414: success, clean runner, cache miss, original backup artifact source, verified SHA256 and Blender 5.0.1. Runtime 15.838056074s, initial cache lookup 0.226367847s, version/checksum verification 0.414735438s, cache save boundary 1.999809625s. Archive 374154072 bytes. Cache save confirmed at 2026-12-09T09:48:26.0456886Z. Independent restore request commit ee011f219893fc74edb68d43ad496dd91747c1c2, run 48274627630. Do not treat seed success alone as proof of a cache hit.

Production decision: retain the existing pinned archive and bounded fallback. If a future authorized large matrix has a cold dependency cache, consider seeding once on its own branch before releasing many shard jobs, with the exact same cache path/key/version and checksum verification. If a cache is already present, avoid a redundant seed runner. The extra stage barrier may hurt small jobs; cache hits also transfer bytes and extract Blender. Measure the real restore+runtime+checks against the available fallback before adopting prewarming. Cache entries are scoped to branch/default-branch accessibility and subject to eviction. No changes to active production branches, repository cache settings, cache quota or paid features.

## Verified independent restore

Restore run 48274627630 (commit ee011f219893fc74edb68d43ad496dd91747c1c2), job 148201050789: completed success. Clean runner check passed; exact same audit cache key hit, 374116020 compressed cache bytes, 374154072 restored archive bytes, original SHA256 and Blender 5.0.1 verified. Runtime source cache; no BLENDER_TRY lines, despite intentionally unavailable fallback ID 1. Cache restore boundary 6.145100629s; runtime 10.011835421s; final version/checksum check 0.559588193s. V10_RUNTIME at 2026-12-09T09:49:22.3377268Z (16:49:22 ICT). No scene loaded, no media output. The connector exposes no runner ID/name here; distinct workflow run/job IDs plus pre-restore absence of the archive are the actual independent-clean-job evidence.

Comparable measured sum (restore lookup/transfer + runtime + version/checksum): cold 16.479159359s, warm 16.716524243s, warm minus cold 0.237364884s. Cold also paid 1.999809625s to save the cache; do not count cache creation as required for every ordinary cold setup. This single paired audit does NOT show a speed gain over the unusually fast live backup artifact; warm is about 0.24s slower under these observed conditions. The demonstrated benefit is exact cross-workflow cache recovery, avoiding dependency on the short-lived backup and public mirrors on a valid hit. Cache restoration still transfers about 374MB and extracts the archive. Prior cold unavailable-artifact fallback is separate evidence, not a controlled comparison. The isolated audit key cannot be assumed present on production branches. No new tests needed merely to reproduce this pass.

Next useful infrastructure improvement: review the pinned city input artifact's expiry and feasible verified same-branch dependency caching, before considering future opt-in prewarm. Avoid speculative workflow versions and do not resume EP02.
