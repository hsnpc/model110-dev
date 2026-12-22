# MODEL 110 · v0.0.15 engineering record

20 December 2026 · Android version code 15 · Baseline v0.0.14

[Measured results](../../validation/v015/README.md) · [Piano viewer](../../validation/v015/piano/index.html) · [Proposed milestones](PLAN.md) · [Run the comparisons](../../tests/release15/README.md)

## Changes in the app

### Fast high notes

The MONO MIC chromatic path can now publish a measured upper-register change before the long-window tracker has switched notes. The helper in `mono/treble.cpp` looks for a rising, dominant short-window peak at or above 2,050 Hz. It requires recent high-register context, a 68–700 cent change, adequate local prominence and coherence, and energy relative to both the previous line and the longer transform. The two disjoint blocks used by `coherentStrike` test the waveform independently of the two overlapping FFT windows.

A strong lower series, or a strong lower vibration of a metal tine even at a noninteger ratio, can veto the change. A narrow exception handles apparent roots around 880–1,145 Hz in a fast treble passage. A line close to three times that apparent root needs direct measurement, a nearby preceding high note and weak supporting evidence for the lower interpretation. The algorithm never derives the reported pitch by multiplying a low estimate.

The helper runs at output correction in `mono/octave_decision.cpp`. The existing correction phase bank tracks the observed pitch. Renewals require a matching peak in the current hop. The incoming track wins on agreement. A new high correction can appear in a blank hop only with verified attack evidence. This path cannot directly change the HMM, spectral noise learning, persistence scores, main tuning loop or release anchor. The correction phase bank is separate from the main tuning loop. It can change which strobe bands have useful measurements. The 48 kHz auxiliary harmonic detector is still used by normal tracking. Corrected hops use the measured short spectrum.

### Quiet high attacks in Strong

When both regular searches lack a credible observation, the existing B7-and-higher fallback can operate in Strong with additional restrictions on concentration, the ratio to the low impact and the upper-band level. Its minimum frequency moves with A4. The initial strike needs a measured line in both spectra, coherent waveform blocks and no credible competing root. A very young matching track can receive weaker support below the ordinary entry score. Standard retains its previous fallback. This exception participates in normal tracking, so it can still alter the onset history of later repeats.

### Octave changes

When an established lower root loses its score under a swelling second partial, a new check can restore the measured root as an equal-score contender. It requires a stable root and independent third partial in both spectra, a close 2:1 ratio, little evidence of an independent upper series and a consistent relative phase. Two disjoint Hann windows compare the phase of 2f with twice the phase of 1f. An existing tracker preference breaks the tie. A loud second partial alone cannot establish this exception.

Conversely, output correction previously restored an old root after the tracker had actually found the next octave. The repair now steps aside if the old root is fading, the upper line has separated in frequency and the fast spectrum resolves the upper note with its own second and third partials. The decision stays local to the existing repair band. These tests cannot resolve acoustically identical waveforms.

### Scope and packaging

The seven changed app files are listed in [source-changes.txt](../../validation/v015/metadata/source-changes.txt). The existing source layout remains intact. No new response control, preset behavior, POLY rule, global hard gate, filter coefficient, note range or audio logging path was added. The two localized history entries contain the same three changes. The version badge and Android metadata are updated. The README is unchanged. The private archive preserves the owner's ignored SDK settings. The root ignore rules cover the app release directory.

## Why the implementation changed during validation

1. Broad rejection bypasses in the original design study sometimes gained a few hits at the expense of previous-note returns or more convincing false pitches. The additional [instrumented trials](../../validation/v015/gates/README.md) found useful exceptions and several inconclusive results. The 43-site inventory is a map of investigation sites. Only named counterfactual experiments establish any measured effect.
2. The first joint experiment advanced high candidates inside the tracker and relaxed a Strong veto. It produced a false high run over an mbira and affected harp and struck-instrument readings. A stronger lower-line veto helped the isolated kalimba cases. Preserving the previous high context fixed the mbira case.
3. The next tracker-level experiment reached 137 / 150 / 150 timely upper hits in 234 trials, but lost 6 / 7 / 7 existing upper hits. It also lost one louder Pro Strong C8, delayed descending bass transitions in the complete performance and introduced a sustained fourth harmonic around 415 Hz over G♯2. The [rejected comparison](../../validation/v015/experiments/README.md) records why these gains were declined. Short crops alone hid that problem. A changed track can influence the frequency bands protected from ambient learning and the analysis window. The exact contribution of each feedback mechanism was not separated.
4. Publishing the high change only after normal selection prevented those downstream losses. Preserving existing successful note changes took priority over maximizing a single score. The previously accepted v0.0.14 engine and this release are identified in [the host record](../../validation/v015/host/README.md).
5. A synthetic rate stress test found that an already recovered high line could follow a peak past the analysis ceiling at low sample rates. The release rechecks the upper limit before renewal. In 96 stress trials, the former 32 trials with excursions returned to the baseline 13. The ordinary tracker can still report near-boundary excursions under those artificial sweeps.

## Follow-up priorities

* Reduce a return to the previous pitch after a short correct run, particularly during descending scales. Do not extend the last frequency without fresh acoustic evidence. Check simultaneous loss of upper harmonic strobe bands on corrected frames.
* Revisit the additional C8 sequence and the weakest first repeat in the primary group. Require complete, zero-pad playback as a separate acceptance check. Quiet high notes at the highest A4 settings are underrepresented among the recoveries.
* Recheck independent octaves over ringing lower notes, unison spread and vibrato with further live recordings. Inspect the measured 985 and 1079 scoring exits under conflicting notes and quiet room noise before changing their thresholds.
* Record native debug traces on an Android device to establish callback timing, route behavior, dropouts and actual strobe motion. The host results only measure the supplied signal paths.

## Late field review

A real kalimba G4 at 23.433 s in 2607 showed a newly extended 2.5 kHz run in Strong. With 1,792 leading samples the short spectrum contained prominent, phase-stable components near 341 and 388 Hz. Each had just under twice the amplitude of the upper mode. The older amplitude test allowed a new high observation during a blank, followed by two existing wrong readings. For strong, coherent lower evidence, the final guard accepts a lower-to-upper amplitude ratio above 1.5 as a veto. The original threshold remains for less stable lines. The two existing wrong frames remain. The [field review](../../validation/v015/field/README.md) records the comparison. The complete regression campaign was restarted on this revision, including the low-rate renewal check.
