# Narrow screens during development

An initial extraction moved the slope calculations and the turn correction to a separate translation unit without changing the algorithm. The 612-stream continuity test reproduced the dev3 table of 46,512 full-frame observations by digest. The SHA-256 of both candidate.csv manifests was 7f59d8095ce75d69e120653afcf5384bd1b29c055d115a6a08e0f92cd1d56255.

[Slow-motion screen](slow.csv) uses the same 36 generated trials for all variants. The pilot diffs are relative to the final mono/settling.cpp. They are retained as diagnostic text. The small recording screens use only 18 earlier changed streams. They cannot stand in for the full bank.

- [First version](one.diff) and [recording check](one.csv). The short phase estimate alone could continue over an inconsistent motion. Against the dry guide on G5 diatonic harmonica, summed absolute error rose by about 17 cents in two changed callbacks per profile in Basic and Standard. This motivated a full-window consistency check.
- [Second version](two.diff) and [recording check](two.csv). Requiring recent and longer slopes to agree removed the changes on the G5 example.
- [Third version](three.diff) and [recording check](three.csv). The preceding short window adds evidence for the relative motion. This version retained the slow-panel results used in the final build. The bass consensus was evaluated separately.

The C7 diatonic harmonica remained mixed. The sum improves over profiles, with individual losses in Basic and Strong. The less favorable outcomes are included in the [broader comparison](../holdout/README.md). The final [pitch transitions](../curves/README.md) and [low-register probes](../settle/README.md) use the archived production core.

## Five-hop cutoff and revision

The first complete candidate combined version three with the low-register consensus and stopped measuring after five follow-up callbacks. Its SHA-256 starts with 3036192c. The [difference from the final version](five.diff) and [source inventory](five/app.sha256) identify it. It completed the native recording panel. The partial offset and level runs were superseded when the handoff was revised. The final comparison uses fresh captures on the revised core.

The original 100–600 ms check missed a return at 73.10 ms after the end of a 0.75-cent turn. Signal 104 entered ±1 cent in all three modes and then jumped out by over 13 cents at expiry. [Observer](five/observed-summary.csv) · [Early checks](five/first-100ms-summary.csv) · [Longer-window checks](five/confirm-summary.csv)

The final build can measure up to three additional callbacks only with stationary and mutually consistent evidence. On the same signal, the maximum post-arrival error is now below 0.11 cent. The 729-trial panel includes this case and has been used to inform the revision. New generated signals and a separate recorded confirmation are evaluated independently. The [equal-time comparison](../curves/equal-time.csv) includes both clocks for every trial.

The [17 frozen positions](five/anchors.csv) are every row where the confirmation panel observed a positive time after stop at follow-up age five on the discarded candidate. They are also used to test a [new adjustment that starts during release](../curves/next-turn-summary.csv). The new waveform generator reconstructs the full input and checks the original PCM before altering the suffix.
