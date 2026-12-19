# Final v0.0.9 regression replay

The candidate archive SHA-256 is be22b083bbc3a8fd66cf22ad3b295e24cb6afc7e76f033176351d5df83ef6484. The reference is the original v0.0.8 native archive, SHA-256 dd302304dc20616c23baaca094b760759f5d9786777c7689e53ec17d54115ec3. This comparison uses the unchanged recording plans and original screening. Independent source rebuild and version metadata checks are in the release package. No Android-device performance claims follow from these host replays.

## Primary result

All 18,018 range trials and 378,268 analyzed frames have exactly equal CSV contents to v0.0.8 after gzip decompression. The panel contains 6,494 direct recording trials, 10,504 transformed recording trials and 1,020 harmonic controls. Its fixed 3,191-input screened subset per mode retains the v0.0.8 acquisition and error counts below. There are zero changed direct or transformed status strips. Exact numerical equality in this early 500 ms window does not establish identical behavior in late tuned or decaying sound.

| Screened direct metric | v0.0.8 Standard | v0.0.9 Standard | v0.0.8 Strong | v0.0.9 Strong |
|---|---:|---:|---:|---:|
| Acquired | 3010 | 3010 | 2917 | 2917 |
| Clean acquisition | 2685 | 2685 | 2658 | 2658 |
| Completely untracked | 81 | 81 | 151 | 151 |
| Any wrong frame | 404 | 404 | 349 | 349 |
| Any octave event | 144 | 144 | 115 | 115 |
| Held wrong target | 194 | 194 | 154 | 154 |

All 259 daily checks, 36 transitions, 24 range/config/POLY checks and eight live reference checks pass. The 56 diagnostic cases are unchanged, including unresolved sparse modulation and turn observations. The separate parity replay has 232 exactly matching POLY output rows and chunk-invariance checks. All 20 Gemini suites passed all 250 executed checks, including the CPU occupancy check. Nineteen private recording checks remain unavailable. The 1,432 edge cases are unchanged in every non-wall-clock field. The earlier 288 dynamic trial metrics, 108 phase summaries, 22 gap checks and 56 paired recorded-turn summaries are unchanged. Improved tuning outcomes must be evaluated on the expanded motion tests and field recordings, especially those which originally produced long locks.

## Data integrity

The baseline crosscheck reproduced selected native and probe observations from the retained v0.0.8 archive. The comparison checks exact archive and executable identity, input plan identity, trial keys, frame positions, status strings, catalog hashes and recording hashes. The compressed payloads can contain different gzip metadata. See exact-comparison.json for uncompressed SHA-256 equality.

The probes replay completed all 10,504 cases and emitted its complete manifest before the shell wrapper returned status 2 while its source was being updated. The independently rerun report passed all consistency and input-hash checks, and every trial and frame is byte-identical to the reference. The wrapper issue is recorded separately in stage-status.csv. The final replay.sh passes syntax validation. An abandoned previous candidate has no data in this directory.

## Legacy extended-window replay

The original 657 recording clips were replayed at 44.1/48 kHz, direct and simulated MIC input and Standard/Strong modes. All 5,256 trial rows and 370,120 frame rows were byte-identical to v0.0.8, as were all 384 alignment trials, 64 handoff trials, 4,288 handoff frames, 19 review rows and the continuity summaries. The original screening of 638 clips per stage/rate/mode was unchanged; for the 627 screened clips with at least one second of input, all 5,016 mode/rate/stage late-window trials (105,336 frames in the 500–1000 ms window) retain their correct, missing, octave and other wrong-frame counts and complete correct-lock counts. This retains existing failures rather than proving accuracy on every instrument or field condition.

The legacy shell wrapper returned the same live-edit EOF after data collection and the original comparative report. The independent exact compare, input-manifest check and renamed 008/009 legacy and late-window report completed successfully. Both the error and independent validation success are recorded separately; see stage-status.csv and legacy-report.log.
