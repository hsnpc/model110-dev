# Generated pitch changes, release and vibrato

[Main report](../README.md) · [Interactive confirmation traces](../index.html) · [Implementation](../../../tests/v0.1.1-dev6/README.md)

The signal generators supply the instantaneous carrier, turn or interval between sounding components. A value near the nominal chromatic note can still be wrong for the current waveform. Generated pitch trajectories give an exact target or a known range. They simplify inharmonicity, attack and room effects. The recorded tests complement these controls.

## Tests

- [Confirmation](confirm-summary.csv) repeats 729 post-vibrato turns including zero changes. Both versions reached 727 targets and held 700 within one cent and 726 within five cents. Three streams changed before the evaluation interval. No scored arrival changed.
- [Small turns](step-summary.csv) places 324 follow-up adjustments after a slow modulation. This includes 36 stationary controls. All 324 arrived and 312 were held within one cent, with the same early and late measurements.
- [Correction expiry](limit-summary.csv) uses 992 trials in three non-overlapping groups. Named actions in subsequent rows reuse these trials. The 384 second movements include changes of a quarter cent, two cents and twenty cents in both directions. The timer, start and reference pitch remain fixed. [Long notes](long-note-summary.csv) extend observation through delayed turns, a mute or a note change.
- [Sweep](summary.csv) includes 1,377 trajectories with multiple sample rates, reference settings and registers. Differences appear in [changes.csv](changes.csv) and [frames.csv](frames.csv). The separate [slow panel](slow/summary.csv) compares the dev6 row with [dev5](../../v0.1.1-dev5/curves/slow/summary.csv). Its 1,980 positions belong to 36 signals.
- [Stress](stress-summary.csv) reports two 540-trial schedules, including the previously held-back seeds. The reference interval spans the instantaneous component pitches. Step error is the measured step minus the movement of the component midpoint. An opposite step must exceed five cents and oppose a moving reference. These are different quantities. [Changed trials](stress-focus.csv) and [neighboring frames](stress-neighbors.csv) isolate the contributions of individual rules.

## Two labels, one waveform

The development stress fixtures named `one_moves` and `shared` at seed 8 impose a zero-cent turn. Their PCM hashes match. In Standard the seventh candidate changed seven readings during the end of vibrato. Both labels counted an extra sample more than five cents beyond the component interval and two extra step errors over five cents. The output returned to the ordinary path before the nominal stop.

[Independent replay](cancellation-summary.csv) uses this input once in each mode. The recorded peak changes occurred in Standard. In the intermediate build, removing the consistency condition led to 14 samples outside the five-cent band and 12 large step errors across all three modes. Both dev5 and the final build have 13 and 10 respectively, with byte-identical results on those three streams.

[Nearby variations](cancellation.csv) add 48 combinations of pitch, separation, level, relative phase and turn, each in three modes. All 144 keep the same aggregate component error, large steps, opposite steps and hold counts in the three builds. A changed stream hash can reflect an edit before the scoring interval. The additional panel supports the narrow correction but offers no evidence of a wider gain.

Of the 384 follow-up movements, all arrived. Both versions retained 349 at two seconds. No earlier or later crossing was observed on the paired change trials. The expiry and fresh groups use different evaluation schedules.

## Summary across the generated sets

The two sets of 540 stress trials have 4 and 8 changed streams, respectively. The 5-cent component errors are unchanged at 8,221 and 8,600 samples. Opposite steps and step errors above five cents are unchanged on both schedules. No continuous hold was lost at 500, 1,000 or 2,000 ms. The second schedule reached one cent earlier on two trials with no later arrival. The 1,377 sweep responses match exactly. The slow control and 112 extended note trials retained the same aggregate scores.
