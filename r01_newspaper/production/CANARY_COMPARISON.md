# R01 native settings canary candidate

Status: authorized native settings study. This snapshot intentionally includes draft story framing/hand work for cost measurement; it is not full-story quality approval. The active three-proof run remains at commit `57e864e631939d32ffbf13a9b286eabc7462e18d`.

The comparison uses the same eight baked samples in pinned Blender 5.0.1 with two complete presets: native 540×960, author final, 24 samples; and native 1080×1920, author preview, 16 samples. This compares a production choice, not the isolated effect of resolution or samples. Both use DOF 0 and blur 0. There is no image enlargement step.

| Bake | One-based local frames | Review focus |
|---|---:|---|
| opening | 31, 103 | Street depth, repeated readers, paper details and light/shadow readability |
| baker | 76, 182 | Cake/body overlap around the impact; face/material appearance in the close reaction |
| climax | 105, 240 | Hand/valve connection; water, fire and wide-scene visibility |
| story F0831 | 24 | Indoor family scene with the newspaper held by the hero |
| story F2239 | 16 | Newsroom characters and held cup |

The matrix contains ten jobs and sixteen images. Two samples from the same proof and preset share one scene build. Each story scene currently has one sample per preset, so its elapsed time includes startup and cannot establish a steady-state frame cost by itself.

Use `python r01_newspaper/production/build_canary_config.py` to refresh the candidate's real bake hashes. This does not modify `run_config.json`, publish code, or start Actions. After the owner chooses the scope and freezes inputs, that candidate can be submitted through the existing R01 path trigger.

Each artifact retains the original PNG dimensions and receipt timings. Compare framing, materials, paper legibility, shadows, water/fire visibility and measured wall time at the same pose before selecting a preset. Still results do not establish motion quality; the existing motion proofs are reviewed separately. This candidate contains only sixteen still frames.
