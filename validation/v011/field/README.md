# Field comparison · v0.0.10 → v0.0.11

The archived replays cover recordings 2592, 2593 and 2594. Each version ran all 54 combinations of three whole recordings, two suppression profiles and nine zero-padding offsets. The unmodified v0.0.10 driver reproduced the complete prior CSV output byte for byte on all 54 runs. See [the scoring method and reproduction instructions](../../../tests/release11/field/README.md).

On the three primary chromaharp windows, off-guide voiced readings fell 96.7% in Standard and 41.1% in Strong. Blank readings fell 8.0% and 20.0% respectively. The Standard improvement includes a tradeoff in the 948 Hz window, where blank readings rose from 26 to 65. The Strong result in that window still includes 263 suspect readings across nine starts. It missed the goal of halving fourth-partial capture.

## Chromaharp harmonic errors

Each count is a native hop of about 23.83 ms. Near, off and blank are disjoint. Suspect is the part of off within ±50 cents of the previously identified alternative pitch. At least three consecutive suspect hops flag a start. The three primary windows cover one fifth partial in 2592 and two fourth partials in 2593. The fourths row is a subset. Starts on the same waveform are correlated. These selected windows cannot estimate an overall error rate for instruments.

| Mode | Window | Hops | Near | Off | Suspect within off | Blank | Flagged | Longest suspect run |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Standard | Three primary windows | 1908 | 1314 → 1734 | 420 → 14 | 409 → 8 | 174 → 160 | 14 → 0 / 27 | 96 → 2 |
| Standard | 2592 · 192 / 973 Hz | 869 | 606 → 771 | 115 → 3 | 109 → 0 | 148 → 95 | 2 → 0 / 9 | 96 → 0 |
| Standard | 2593 · 236 / 948 Hz | 616 | 387 → 540 | 203 → 11 | 198 → 8 | 26 → 65 | 9 → 0 / 9 | 41 → 2 |
| Standard | 2593 · 261.5 / 1,050.7 Hz | 423 | 321 → 423 | 102 → 0 | 102 → 0 | 0 → 0 | 3 → 0 / 9 | 47 → 0 |
| Standard | Both fourths | 1039 | 708 → 963 | 305 → 11 | 300 → 8 | 26 → 65 | 12 → 0 / 18 | 47 → 2 |
| Strong | Three primary windows | 1908 | 1435 → 1625 | 453 → 267 | 444 → 263 | 20 → 16 | 13 → 8 / 27 | 96 → 38 |
| Strong | 2592 · 192 / 973 Hz | 869 | 747 → 869 | 122 → 0 | 114 → 0 | 0 → 0 | 3 → 0 / 9 | 96 → 0 |
| Strong | 2593 · 236 / 948 Hz | 616 | 284 → 333 | 312 → 267 | 311 → 263 | 20 → 16 | 9 → 8 / 9 | 42 → 38 |
| Strong | 2593 · 261.5 / 1,050.7 Hz | 423 | 404 → 423 | 19 → 0 | 19 → 0 | 0 → 0 | 1 → 0 / 9 | 9 → 0 |
| Strong | Both fourths | 1039 | 688 → 756 | 331 → 267 | 330 → 263 | 20 → 16 | 10 → 8 / 18 | 42 → 38 |

Matched changes in the three primary windows show whether lost wrong pitches turned into useful readings or silence.

| Mode | Off → near | Off → blank | Blank → near | Blank → off | Near → off | Near → blank |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 399 | 10 | 56 | 0 | 3 | 32 |
| Strong | 214 | 0 | 3 | 3 | 25 | 2 |

### Additional diagnostics

The 110-hop and low-decision probes overlap larger windows. The 110-hop probe passed the target with 108 near and two blank readings. The low interval has genuine low-frequency energy. The ambiguous low case remains open. The third and octave cases were visible on the original screen. All stay outside the primary count.

| Mode | Window | Hops | Near | Off | Suspect within off | Blank | Flagged | Longest suspect run |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Standard | 192 Hz decision | 110 | 0 → 108 | 106 → 0 | 103 → 0 | 4 → 2 | 1 → 0 / 1 | 103 → 0 |
| Standard | Low decision | 34 | 0 → 0 | 33 → 33 | 33 → 33 | 1 → 1 | 1 → 1 / 1 | 33 → 33 |
| Standard | 129.4 / 43.15 Hz | 351 | 53 → 53 | 268 → 268 | 267 → 267 | 30 → 30 | 8 → 8 / 9 | 37 → 37 |
| Standard | 419.6 / 139.8 Hz | 339 | 339 → 339 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 / 9 | 0 → 0 |
| Standard | 462 / 924 Hz | 729 | 729 → 729 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 / 9 | 0 → 0 |
| Strong | 129.4 / 43.15 Hz | 351 | 143 → 143 | 180 → 180 | 179 → 179 | 28 → 28 | 7 → 7 / 9 | 33 → 33 |
| Strong | 419.6 / 139.8 Hz | 339 | 339 → 339 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 / 9 | 0 → 0 |
| Strong | 462 / 924 Hz | 729 | 729 → 729 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 / 9 | 0 → 0 |

## Piano

A hit requires three consecutive hops within ±50 cents before the specified deadline. Each trial is an attack at one offset. The 212 attacks combine chromatic passes and black keys. The C6–C8 and F7–C8 subsets use only the chromatic passes. C8 repeats are separate. A held pitch can qualify without proving a new attack.

| Mode | Notes | Trials | Hits | Range per start | Gained | Lost | Slower by more than one hop |
|---|---|---:|---:|---:|---:|---:|---:|
| Standard | All 212 | 1908 | 1521 → 1521 | 165–175 → 165–175 | 0 | 0 | 0 |
| Standard | Chromatic | 1584 | 1222 → 1222 | 132–143 → 132–143 | 0 | 0 | 0 |
| Standard | Black keys | 324 | 299 → 299 | 32–34 → 32–34 | 0 | 0 | 0 |
| Standard | C6-C8 | 450 | 331 → 331 | 34–41 → 34–41 | 0 | 0 | 0 |
| Standard | F7-C8 | 144 | 61 → 61 | 4–10 → 4–10 | 0 | 0 | 0 |
| Standard | Stronger C8 | 36 | 34 → 34 | 3–4 → 3–4 | 0 | 0 | 2 |
| Standard | Weaker C8 | 27 | 0 → 16 | 0–0 → 1–3 | 16 | 0 | 0 |
| Strong | All 212 | 1908 | 1563 → 1563 | 166–179 → 166–179 | 0 | 0 | 0 |
| Strong | Chromatic | 1584 | 1262 → 1262 | 132–145 → 132–145 | 0 | 0 | 0 |
| Strong | Black keys | 324 | 301 → 301 | 31–34 → 31–34 | 0 | 0 | 0 |
| Strong | C6-C8 | 450 | 358 → 358 | 37–44 → 37–44 | 0 | 0 | 0 |
| Strong | F7-C8 | 144 | 76 → 76 | 6–11 → 6–11 | 0 | 0 | 0 |
| Strong | Stronger C8 | 36 | 34 → 34 | 2–4 → 2–4 | 0 | 0 | 0 |
| Strong | Weaker C8 | 27 | 0 → 0 | 0–0 → 0–0 | 0 | 0 | 0 |

All 212 annotated attacks retained their hit status across all nine starts in both profiles. The four stronger C8 repeats retained every previous hit. In Standard, stable detection took 48 ms longer at 81.65 s on +768 and 95 ms longer at 80.85 s on +1,792. The weak C8 repeats improved in Standard. Strong still missed all three at every start.

The three weaker C8 attacks are shown individually. The last two columns count hits after at least two blank readings immediately before the qualifying run.

| Attack in seconds | Standard hits / 9 | Strong hits / 9 | Standard after gap | Strong after gap |
|---:|---:|---:|---:|---:|
| 82.52 | 0 → 2 | 0 → 0 | 2 | 0 |
| 83.07 | 0 → 8 | 0 → 0 | 8 | 0 |
| 84.15 | 0 → 6 | 0 → 0 | 6 | 0 |

Across those 212 attacks, the following disjoint onset windows exclude the first 100 ms and stop before the next note or 500 ms. Off readings may include delayed handovers. A failed hit includes brief correct runs, voiced misses and blank-only events.

| Mode | Hops | Near | Off | Blank | Events with only blank readings in hit window |
|---|---:|---:|---:|---:|---:|
| Standard | 11240 | 5847 → 5847 | 4742 → 4743 | 651 → 650 | 17 → 17 |
| Strong | 11240 | 6156 → 6156 | 4552 → 4552 | 532 → 532 | 21 → 21 |

## Moving pitch and the recorded display

The table uses the median of voiced pitch medians across offsets. Phone values come from the recorded v0.0.10 DETECTED field. The microphone samples available to the original app are unknown. A phone stall or label cannot be diagnosed from host replay alone.

| 2593 interval in seconds | First line Hz | Phone Hz | Standard Hz | Strong Hz |
|---|---:|---:|---:|---:|
| 114.18–114.45 | 259.05 | 258.98 | 259.86 → 259.83 | 259.86 → 259.87 |
| 114.94–115.29 | 262.20 | 260.24 | 262.52 → 262.53 | 262.93 → 262.91 |
| 115.8–116.6 | 264.12 | 260.24 | 264.31 → 264.31 | 264.36 → 264.35 |
| 117.1–117.75 | 266.91 | 260.24 | 266.77 → 266.77 | 267.57 → 267.56 |
| 122.85–123.33 | 258.67 | 258.47 | 258.41 → 258.41 | 258.39 → 258.39 |
| 123.87–124.9 | 261.09 | 258.53 | 258.59 → 258.59 | 258.58 → 258.57 |

The first rise remains visible on native replay. The smaller rise at 123.87–124.90 s still lags the 261.09 Hz acoustic line in both versions and profiles.

The first rise remains visible on native replay. The smaller rise at 123.87–124.90 s still lags the 261.09 Hz acoustic line in both versions and profiles.

The original screen met the three-reading criterion on 147 of 176 chromatic keys. DETECTED was blank on the seven C8 repeats. These phone readings are separate from the version comparison.

## Exploratory follow-up

These additional decays and pitch changes in 2592 and 2593 were selected during review of earlier candidates. The 2592 Standard results at 87.2 Hz and 200.6 Hz retained their prior counts. A previous candidate increased third-partial errors during a 379 Hz decay. That increase was absent from the shipped Standard replay. The 255 Hz and 261.3 Hz regions include fades. All remain independent from the preselected scores. The full-stream difference log includes every change of voicing or pitch shift over 50 cents between the two native releases.

| Mode | Window | Hops | Near | Off | Suspect within off | Blank | Flagged | Longest suspect run |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Standard | 2592 · 53.00–54.20 s · 87.2 Hz | 453 | 126 → 126 | 154 → 154 | 146 → 146 | 173 → 173 | 3 → 3 / 9 | 49 → 49 |
| Standard | 2592 · 111.20–112.50 s · 200.6 Hz | 491 | 378 → 378 | 16 → 16 | 0 → 0 | 97 → 97 | 0 → 0 / 9 | 0 → 0 |
| Standard | 2592 · 136.20–138.90 s · 379 Hz | 1020 | 749 → 750 | 166 → 166 | 163 → 163 | 105 → 104 | 4 → 4 / 9 | 87 → 87 |
| Standard | 2593 · 78.45–79.35 s · 306 Hz | 340 | 253 → 253 | 52 → 52 | 0 → 0 | 35 → 35 | 0 → 0 / 9 | 0 → 0 |
| Standard | 2593 · 108.10–109.10 s · 252 Hz | 378 | 248 → 278 | 130 → 100 | 0 → 0 | 0 → 0 | 0 → 0 / 9 | 0 → 0 |
| Standard | 2593 · 109.35–111.15 s · 255 Hz | 680 | 587 → 576 | 34 → 35 | 0 → 0 | 59 → 69 | 0 → 0 / 9 | 0 → 0 |
| Standard | 2593 · 125.10–125.90 s · 261.3 Hz | 302 | 79 → 53 | 1 → 0 | 1 → 0 | 222 → 249 | 0 → 0 / 9 | 1 → 0 |
| Strong | 2592 · 53.00–54.20 s · 87.2 Hz | 453 | 453 → 453 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 / 9 | 0 → 0 |
| Strong | 2592 · 111.20–112.50 s · 200.6 Hz | 491 | 193 → 193 | 237 → 237 | 0 → 0 | 61 → 61 | 0 → 0 / 9 | 0 → 0 |
| Strong | 2592 · 136.20–138.90 s · 379 Hz | 1020 | 877 → 882 | 110 → 119 | 107 → 115 | 33 → 19 | 6 → 7 / 9 | 28 → 28 |
| Strong | 2593 · 78.45–79.35 s · 306 Hz | 340 | 220 → 220 | 73 → 73 | 0 → 0 | 47 → 47 | 0 → 0 / 9 | 0 → 0 |
| Strong | 2593 · 108.10–109.10 s · 252 Hz | 378 | 312 → 292 | 66 → 86 | 0 → 0 | 0 → 0 | 0 → 0 / 9 | 0 → 0 |
| Strong | 2593 · 109.35–111.15 s · 255 Hz | 680 | 599 → 623 | 34 → 11 | 0 → 0 | 47 → 46 | 0 → 0 / 9 | 0 → 0 |
| Strong | 2593 · 125.10–125.90 s · 261.3 Hz | 302 | 104 → 112 | 1 → 8 | 1 → 8 | 197 → 182 | 0 → 1 / 9 | 1 → 6 |

