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
