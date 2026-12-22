# MONO upper partials during decay, v0.0.17 to v0.0.18

[Replay and definitions](../../../tests/release18/tails/README.md) · [Original screen](../../../tests/release18/prestudy/PLAN.md) · [All bank trials](../bank/) · [Experiment log](experiments.csv)

The first panel fixes the time intervals of **60 known v017 errors on 24 recordings**. Repeats across modes, sample rates and routes share the same audio. The second panel replays **19 individual readings** added by v017 into previous gaps. Their denominators and causes differ. The [full bank](../bank/) is needed to check for changes elsewhere.

## 1. A reported harmonic with a lower carrier still present

A persistent window contains at least three consecutive readings at the original upper order inside its fixed late interval. The prior group had previously produced three consecutive readings near the catalog guide. The initial group had no such history. The C♯6 exclusion overlaps the first two groups.

| Frozen group | Windows with persistent uppers, 17 → 18 | Upper readings, 17 → 18 | Restored readings | Recordings helped |
|---|---:|---:|---:|---:|
| All | 60 → 42 | 774 → 439 | 335 | 10/24 |
| Prior | 35 → 26 | 422 → 229 | 193 | 4/11 |
| Initial | 25 → 16 | 352 → 210 | 142 | 6/13 |
| Excluding three electric guitar C♯6 clips | 36 → 24 | 508 → 303 | 205 | 8/21 |

The same two other errors and zero blanks remain in the 776 positions. Five windows regained every reading. Thirteen additional windows lost the persistent run but still contain errors. Intermittent switching remains visible in the reported pitch, for example on the electric guitar C♯6 clip ending in 112. A new scan can split or merge segments and give a different run count. Compare the same cells in [v017](v017-runs.csv) and [v018](v018-runs.csv) for this question.

The corrected readings comprise 130 second and 205 third partials. All fourth and seventh partial errors remain. Gains come from plucked instruments (228) and pitched percussion (107). The two bowed and two piano sources in this panel had no gain. The other four families contributed no cases to this strict subset. [Detailed breakdown](run-summary.csv).

The average recovered share of selected positions was 31.9% across the 24 equally weighted upstream recordings. The central 95% bootstrap interval was 16.4% to 48.0%. Excluding all three electric guitar C♯6 files gives 31.1% across 21 sources, with an interval of 14.1% to 49.5%. These [source comparisons](source-summary.csv) describe historical failures selected with knowledge of v017. Extrapolation to general tuner accuracy would introduce selection bias.

**Frequency agreement.** Of the 335 newly on-guide measurements, 303 had a usable [local two-window check](v018-precision.csv). The median absolute difference was 0.64 cents and the 90th percentile was 2.51 cents. Differences exceeded five cents for 13 positions on Hang D4, classical guitar D5 and electric guitar C♯6. The other 32 corrections lacked a reliable local estimate. The check uses the same recording as the detector and cannot establish absolute tuning accuracy.

## 2. Extra upper readings during a gap

For this panel the local carrier takes precedence over the nominal note. All nine erroneous extensions became silent, comprising six on Hang F4, two on viola C3 and one on violin A3. The earlier wrong upper readings can persist. The estimate for each of the ten detuned đàn tranh C♯4 readings stayed unchanged. [Previous positions](v017-extensions.csv) · [Current positions](v018-extensions.csv).

The [617 native or offset replays](v018-retained.csv) that had changed in v017 lost no previously on-guide position and gained no off-guide position. Nine previously off-guide positions became unvoiced. These are the same nine extensions.

## 3. Separate experiments

The [isolated runs](ablation/) apply a single branch or a combination to the v017 core. D2 uses a pre-release decay threshold. D3 uses the release threshold. The integrated release also includes motion changes. Its host archive is identified in [the build record](../build/build.json).

| Variant | Corrected in the 776-position panel | Persistent windows | Suppressed upper extensions | Valid detuned readings retained |
|---|---:|---:|---:|---:|
| v017 | 0 | 60 | 0/9 | 10/10 |
| D2, earlier decay veto | 0 | 60 | 9/9 | 10/10 |
| D3, final decay veto | 0 | 60 | 9/9 | 10/10 |
| O4alone, octave_decision.cpp only | 335 | 42 | 0/9 | 10/10 |
| O4, selection and D2 | 335 | 42 | 9/9 | 10/10 |
| O4D3, selection and D3 | 335 | 42 | 9/9 | 10/10 |
| Integrated v018 | 335 | 42 | 9/9 | 10/10 |

[Four independent v017 eligibility probes](legacy.csv) checked whether a simpler change could address the same errors. Lowering the established-note age from 24 hops to three did not change an output hash in either panel. Broadening the third and fourth partial paths separately also had no effect. Expanding the older impact path restored five consecutive readings on a single đàn tranh D♯5 trial but left three upper readings in the same interval. All 60 persistent windows and all nine extensions remained in each probe. These are limited checks of the affected cases. The wider impact path may merit further study on new attacks and is absent from the release.

D2 remeasures the candidate, possible lower roots and nonshared partials in separated windows before filling a blank. A contested anchor can end the extra recovery early. The original limit on repairs remains. The first veto, D1, lost a correct clarinet reading and was rejected.

A separate [field replay](../field/) exposed a kalimba A4 reading lost under both Strong configurations at the same offset. This is one event. For a possible third partial, D3 raises the required lower-root amplitude from 6.5% to 10% of the upper line before declining recovery. This leaves the second-partial threshold unchanged. The frozen extension panel has no kalimba A4 event. Both D2 and D3 pass it, so the field check adds information.

O4 examines an already voiced automatic MONO result. For 2f it needs prior-note support, a clear period, and evidence for an odd partial. For 3f an especially strong and persistent measured lower line may also qualify. Short-window peaks, energy evolution and phase consistency constrain the replacement. A strong long-window first partial agreeing with the period can supply the 2f correction directly. The current lower pitch is measured without reseeding the note tracker. A new attack, a rising independent upper series or an active handoff can prevent intervention. No source name, note label or tuning reference is hardcoded.

Testing a fourth divisor in O2 lost four valid incoming-note hits on the synthetic panel. O3 recovered 353 readings on the 60 windows but changed four recorded overlap traces, including two delayed acquisitions. O4 requires stronger current and previous lower energy around an onset. This gave up 18 of those corrections. The [ten affected overlap trials](rejected.csv) give the v017, rejected and isolated O4 traces at the same zero-based indices. Empty cells in [experiments.csv](experiments.csv) mean the prototype did not run that check.

## 4. New upper note against a ringing lower note

Both versions gave the same post-change classification strings for the 1,008 synthetic and 512 recorded overlap trials. The tests expose an existing limit on handing off to a coincident upper note. Three consecutive readings near the upper target were uncommon in these mixtures.

- All 336 single-voice controls met the three-reading test. On the 672 synthetic trials with a new upper voice, 22 met it. Six were early changes and 16 had the lower series damped.
- For recorded mixtures, 97/512 reached the upper target. Of 408 trials already on the old root for the last three pre-change readings, 51 reached the new target. Free reed and organ mixtures each had zero hits in 64 trials. Eight pairs per family are reused across settings.
- These tasks deliberately align the second voice with a harmonic. Loudness and the continuing lower note affect which voice listeners would follow. Reported hit rates are specific to this test and its designated upper voice.

[Incoming-note breakdown](incoming-summary.csv) · [Synthetic before](v017-overlap.csv) · [Synthetic after](v018-overlap.csv) · [Recorded before](v017-duet.csv) · [Recorded after](v018-duet.csv)
