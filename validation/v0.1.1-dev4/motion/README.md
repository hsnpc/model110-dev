# Movement and original field recordings

[Per-stream identity](identity.csv) · [Changes in outputs](changed-streams.csv) · [Paired scores](overview.csv) · [Per-group scores](groups.csv) · [Dev3 core](dev3-core.sha256) · [Dev4 core](dev4-core.sha256)

The full comparison uses 6,939 streams from two separate captures. All 14 changed streams were in the recorded long panel. Only 38 published frequency readings changed. The [changed endpoints](endpoint-changes.csv) are distinct from the 175 [metric differences](changes.csv), which repeat the same measurements under multiple scoring rules. The independent [settling audit](../settle/README.md) compares every affected recording and the 119 original departures at matched times.

## Historical rules

The original hold rule requires at least 90% of scheduled observations and the final three in range. The strict tolerance is one quarter of the imposed movement, capped at one cent. Long arrival requires three hits within +100 to +600 ms. Off-grid arrival can start at the end of the movement and the endpoint window is shorter. These counts include attempts with missing reference information. All values below were the same in both builds.

| Panel | Movements | Strict arrivals | Strict holds | One-cent holds | Five-cent holds |
|---|---:|---:|---:|---:|---:|
| Long, recorded | 1,440 | 856 | 237 | 489 | 877 |
| Long, generated | 540 | 531 | 341 | 435 | 514 |
| Off-grid, regular | 1,536 | 799 | 198 | 298 | 609 |
| Off-grid, late | 384 | 92 | 38 | 70 | 103 |

The 2,688 off-grid streams include unmoved controls. The median time to three strict hits stayed at 232.69 ms for regular turns and 111.89 ms for the late group, measured on the successful trials. The 360 shape, 432 sweep, 546 synthetic and 60 additional beating controls all retained their outputs. For regular and late scores see the [fixed](fixed-summary.csv) and [own](own-summary.csv) tables. The long report uses three reference conventions. Its historical reference is frozen from the older release, and differs from the later reference named fixed in the general motion comparator. Use the final-held row and the settling audit for the original 119-case question.

## User recordings

The 81 complete replays are three private recordings, three sensitivity profiles and nine input offsets. All 405,906 native callbacks had the same reported frequency, target, detection state and harmonic outputs in the two versions. All 51 [field checks](guards.csv) passed. The digital piano and kalimba results are unchanged. Chromaharp timing met its original midpoint criterion on 485 of 675 turns. The same 190 of 351 repeats of 13 supported turns held at the endpoint. The limitations described in the [dev3 field report](../../v0.1.1-dev3/motion/README.md) remain, including a partial adjustment visible on turn 20. These tests compare the same decoded microphone samples. They do not capture new Android recordings.

[Field outputs](field-streams.csv) · [Plateau trials](plateau-trials.csv) · [Anchor sensitivity](shifts.csv) · [Matched trial groups](paired.csv)
