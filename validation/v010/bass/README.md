# Sub-bass competition

[Reproduction](../../../tests/release10/bass/README.md) · [v0.0.9 baseline](v009.csv) · [Baseline summary](v009-summary.csv)

The 96 controlled cases and two full-recording replay rows were fixed before testing the bass change. Clip 89 also appears in the field report. Do not add those counts twice.

The v0.0.9 baseline acquired 16/16 genuine low notes with a prominent third and a full series, 0/16 with only partials 2, 3 and 6, and 10/16 full plus 2/16 weak transitions from the upper note into the lower one. The continuing upper controls were acquired in all 32 trials, although the off-grid resonance condition had 42 missing frames. The 900 ms handoff measure requires just three consecutive correct frames. The traces show that several acquisitions were very brief.

## Rejected changes to bass selection

A diagnostic build matched the full Standard v0.0.9 native replay byte for byte. At 98.487 seconds, the main analysis still proposed 124.39 Hz at score 4.40. The sub-bass bank proposed 41.46 Hz at 3.68. The electric-piano recovery branch accepted weak nonshared components and erased the stronger main candidate. This is a host replay issue. The phone showed approximately 124 Hz here.

An initial 3:1 guard recovered 11/34 Standard frames in the disputed interval but left 23 untracked. It also lost the subsequent 130 Hz sustain. A 4:1 divisor could displace the incumbent after a 3:1 veto. A second approach required an established four-partial series and agreement between the main pitch and the longer-window periodicity estimate before protecting against both divisors. Across a full replay it recovered 29/34 frames, left five untracked, and preserved all 96 synthetic traces. However, the altered tracking history caused three new high errors around 127.59–127.64 seconds. The Standard engine jumped to 1,181 Hz while the acoustic estimate and baseline were near 312 Hz. The complete Strong replay was unchanged.

Neither experiment is included in the app. A separate output-only check was tested next.


## Release comparison

[v0.0.10 trials](v010.csv) · [Release summary](v010-summary.csv) · [Additional transitions, baseline](entry-v009.csv) · [Additional transitions, release](entry-v010.csv) · [Field results](../field/final/paired.csv)

The release test used the [same native core as the field replay](../field/final_build.json) after the recovery phase reset fix. Native trace digests here cover tracked state, pitch, target, clarity and RMS. Strobe phase is outside this particular test.

The selected approach rechecks a possible one-third error at publication. It leaves the original internal tracker, spectrum adaptation and window selection intact. It requires the previously established upper note, matching upper fundamentals in both windows, and evidence for orders 2–4 of that upper note. Independent support for the bass can veto the correction.

A first output-only candidate could still mistake a genuine new bass for a continuation of the previous high note. In particular, a synthetic 110.13 Hz to 36.71 Hz change retained a strong third and lacked 1f and 2f. The revised safeguard checks evidence at bass orders 4, 5, 7, 8, 10 and 11. Weak coherent lines count more readily at entry. This revision was evaluated against the following separate panels.

- All 96 original synthetic cases retained exact native trace digests between v0.0.9 and v0.0.10.
- All 48 additional hard transitions retained exact trace digests, with 32/48 successors acquired in each version. The six fourth-plus-eighth controls still failed to hand off. These additional cases were used in development. They are not an independent holdout.
- On the Standard host replay of clip 89 at 98.48–99.28 seconds, the upper reference gained 32 correct frames out of 34. The last two observations still fell to approximately 41 Hz. No frame in that interval became untracked. Strong retained 28 correct, two wrong and four untracked. The previously affected 127.50–128.20 s Standard window retained 28/29 correct with one untracked and no off-reference observations.

The local improvement does not establish general accuracy on sparse or missing-fundamental bass sounds. These synthetic controls use an automatic MIC configuration. The new guard does not change fixed targets or pickup routing.
