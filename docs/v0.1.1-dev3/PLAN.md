# Instrument Tuner 110 · 0.1.1-dev3 MONO plan

Proposed on December 23, 2026 · Development branch · Baseline 0.1.1-dev2

**Decision.** Improve how the tuner follows a sustained pitch through a reversal and settles after the player stops. Keep the response improvement on genuine tuning turns. Protect note recognition, subtle adjustments, stationary beats, note changes and independent phase tracking. Application code and test suites are unchanged. All numbers below describe dev1, dev2 or an explicitly labeled analysis of existing output.

## Why the next experiment starts at a reversal

The dev2 source inventory and its validation manifest passed verification. In the portable engine, the output interval is about 23.8 ms. The existing local phase measurement uses three overlapping windows and represents a point about 35.7 ms behind the callback. Initial correction also averages two neighboring observations. A musical pitch can already be turning back by the time these observations agree. These are analysis positions, not a measurement of Android input or display latency.

I reconstructed dev2 from the archived dev1 observations and dev2 pitch deltas. A run is a contiguous set of output differences on a single input. An isolated frame counts as both first and last. These boundaries are diagnostic proxies. Confirm the actual branch and exit reason with instrumentation before changing it.

| Evidence at the callback | Count | Dev1 mean absolute error | Dev2 mean absolute error |
|---|---:|---:|---:|
| Slow simulated modulation, first changed reading | 59 | 11.38 c | 3.75 c |
| Same runs, last changed reading | 59 | 4.59 c | 9.40 c |
| Natural audio, first changed reading | 55 | 5.90 c | 2.76 c |
| Same runs, last changed reading | 55 | 3.79 c | 4.39 c |

The slow panel uses 36 trials, 12 seeds, three profiles and a known ±17-cent trajectory at 1.9–3.1 Hz. The 59 runs come from those correlated trials. On 54 of the 59 last readings, dev2 was farther from the instantaneous trajectory. A last reading is identifiable only after the next callback. Do not use that knowledge in the live engine.

The natural comparison uses only multi-frame runs with an independent guide at both ends. These 55 runs cover 19 recordings. On the last changed reading, 32 worsened at callback time while the mean error at the earlier analysis center fell from 2.41 to 0.88 cents. Natural guides are estimates. A changing physical note can legitimately move outside the interval between two displayed values.

### Do not optimize the raw jump count in isolation

On the simulated slow panel, the true trajectory moved over five cents on 648 of 1,944 adjacent voiced pairs. Displayed steps over five cents rose from 246 to 289. There were 60 new and 17 removed steps. At the first changed reading, 40 new steps ran opposite to the instantaneous pitch motion. Even there, mean absolute error on those 40 readings improved from 14.37 to 4.17 cents. A late correction can be both useful and visibly abrupt.

Count a direction conflict when the output step exceeds five cents and its sign opposes the true step. Under this frozen diagnostic, dev1 had 172 conflicts and dev2 had 189. Also report the absolute error in the step itself. The count above five cents fell from 859 to 764 under dev2. Use both metrics. Add a sensitivity report that ignores near-zero true motion. Do not reward a frozen or muted display.

### Output-only counterfactual

For each dev2 difference run, keep the first N changed readings and substitute dev1 for the remaining readings. Reapply the historical endpoint rule on all 738 short movements. No tracker was rerun. The exercise cannot predict changes in internal state, re-entry or fresh phase estimates.

| Retained observations per run | Short strict holds | Short ±5 c holds | Slow MAE, c | Slow steps over 5 c | Opposing steps over 5 c |
|---|---:|---:|---:|---:|---:|
| 0, dev1 | 82 | 211 | 13.6174 | 246 | 172 |
| 1 | 82 | 213 | 13.3899 | 330 | 207 |
| 2 | 86 | 214 | 13.3380 | 319 | 204 |
| 3 | 86 | 216 | 13.3857 | 300 | 195 |
| 4 | 89 | 216 | 13.4240 | 289 | 189 |
| Unrestricted, dev2 | 91 | 220 | 13.4708 | 289 | 189 |

A two-reading cutoff sacrifices five strict holds, including the hand chime and bagpipe reversals. Do not start by shortening every correction, discarding the onset guard or adding global smoothing.

The inputs for this reconstruction are in the existing Dev archive. Use validation/v0.1.1-dev2/continuity/baseline.npz, baseline.csv and changed.csv with tests/v0.1.1-dev2/continuity/probe.py and score.py. Evaluate the voiced window from 0.50 to 1.80 s, excluding its right endpoint. For natural runs, group bank/local.csv by panel, id, rate, route, mode and pad. Require both e1_c and e2_c at both ends. For short turns, join short/paired.csv and short/frames.csv.gz to validation/v0.1.0/motion/rec/frames.csv.gz on the historical keys. Keep the original validity masks, end_n and tolerance. Check both unrestricted endpoints before interpreting any cutoff.

## Work order

1. Freeze dev2 and reproduce the table above. Add host-only instrumentation to an isolated build. Log the candidate, pre-correction pitch, signed phase slopes, current power and partial agreement, entry, continuation, bridge, re-entry, release, target change, post-dip state and published pitch. Verify identical public output with and without the observer. Keep the phone build free of new logging.
2. Compare the current estimator to a more recent measurement on the same samples. Retain the signs of the two phase slopes that currently contribute an average and absolute spread. Evaluate a short trailing measurement with enough actual cycles, supported by matched upper orders when available. Treat unstable low-cycle estimates, isolated partials and phase changes near minima as uncertain. Do not extrapolate a fixed 36 ms into the future. Use only samples available at the callback.
3. Separate entry from continuation. First trial the continuing correction alone. On corroborated reversal, reduce the contribution of the older measurement and compare fresh evidence with the underlying tracker. Return smoothly when the original estimate catches up. A forced return to an older estimate can itself cause a jump. Preserve existing immediate exits on invalid output, note or target change, re-strike and beat protection. Verify that the same callback cannot silently re-enter the old correction after a confirmed reversal.
4. Test an entry-only adjustment for stale crests. Compare it against the previous candidate and then the combination. Reduce the initial move only if current evidence shows the note is already turning back. Keep fast single corrections and isolated high partials viable. Retain the automatic chromatic microphone scope and the existing approximate 126 Hz floor for this path. Freeze the underlying candidate scores, note selection, Kalman state, other routes and harmonic phase trackers.
5. Treat settling after a true stop as a separate experiment. In 1,440 long trials on recordings, 856 strict arrivals yielded 235 holds. The failure table includes 498 late or interrupted finishes and 115 arrivals outside tolerance at the end. Track time to uninterrupted settling, signed departure, peak overshoot, duration outside tolerance, missing samples and local guide coverage. Report all eligible attempts as well as paired arrivals. Separate actual motion from reference error. Compare the cases with and without an active correction before deciding where to intervene.
6. Run the complete finalist directly on the frozen corpus, including all unchanged keys. A candidate that can change initial admission or re-entry cannot rely on the previous candidate's eligibility proof. Score by source file, family, range, direction, size, starting position and profile. Keep each new regression visible alongside total gains.

## Additional validation

- Reproduce the old slow and fast panels unchanged. Extend to multiple depths and rates, randomized phases, uneven cycles, decaying vibrato, a single bend with a true stop, rapid reverse turns and a slowly shifting tuning center under continuing vibrato. Decouple pitch, modulation rate, alignment, input rate and A4. Score the known instantaneous waveform and the underlying tuning center separately.
- Cover no movement and real movement in unequal two- and three-string beats, with offset minima, asymmetric decay, a single moving constituent, re-attacks and silence. Score a stationary multi-string estimate against its component span. Avoid imposing one correct MONO center on ambiguous moving strings.
- Include ±0.5, 1, 3, 5, 10, 20 and 40-cent moves and larger excursions across semitone boundaries, including 49.7, 50.3 and 56 cents on both sides when applicable. Exercise A4 from 390 to 490 Hz with fractional offsets and the existing C0 and C8 edge protections. Include the same physical audio under several references as well as different actual tunings. A change in A4 alone should not imply a new physical frequency.
- Keep matched dry recordings and independent partial references side by side. Repeat the Iowa piano E3 quick descent that arrived at 172 ms and then left ±1 cent. Review horn and flute departures and the alternative trumpet guide. Inspect the uncorrected harmonica and flute cases. Never round a failed threshold into a pass.
- For the organ, bass recorder and clarinet that ended during correction, obtain a longer original excerpt if available. Otherwise move the controlled turn earlier and label it as a new test. Require at least 500 ms of usable post-release evidence in that test. Censored runs remain unscored for later recoil.
- Replay digital piano, kalimba and chromaharp with all nine starts and three profiles. The chromaharp turn 20 retained a 6.22–6.97 cent shortfall on five supported anchor placements. Check common partials, note transitions and the original output separately. Do not tune thresholds to this recording. Preserve turn 19 as a control for uncertain labels.
- Test prolonged moving tone, slow vibrato and beats on the new roster below. Sample Pro Standard, Pro Strong and Basic Strong with both 44.1 and 48 kHz and varied input alignments. Keep the new controlled motions on these sources out of candidate selection. Use the existing 61 free-reed clips with unseen motion patterns as a separate within-source comparison.

## Proposed adoption rules

| Measure | Dev2 starting point | Decision rule |
|---|---|---|
| Slow opposing steps | 189 | Aim for 172 or less, while keeping callback MAE at or below 13.4708 c and step errors over five cents at or below 764 on the frozen panel. Report raw output steps and the ambiguous near-zero cases. |
| Last observations on the frozen 59 slow runs | 9.40 c | Reduce the paired error at those exact positions. Also find each candidate's own end positions and report missing corrections and total trajectory error. |
| Short and long recorded holds | 91 / 738 and 235 / 1,440 strict, 220 and 877 at ±5 c | Retain successful keyed holds. Seek a reduction from 121 strict post-arrival departures in the long set. Preserve arrivals and review earlier and later timings by key. |
| Direction changes | 222 / 2,880 broad, 56 / 384 direct, 54 / 720 confirmation, 86 / 108 diagnostic strict | Preserve existing gains, including held outcomes and signed response on both legs. Report the diagnostic repeats separately. |
| Off-grid and recordings | 198 / 1,536 regular strict, 38 / 384 late strict, chromaharp 190 / 351 supported repeats | Keep coverage and endpoint protections. Require evidence on multiple sources before claiming broader response gains. |
| Note selection and treble | 69,390 natural trials and 24,693 auxiliary trials | Compare per-frame labels, missing output and lock timing directly. No new wrong notes, octave runs, misses or delayed first locks. Keep the 6,240 treble level tests and 36 transition checks. |
| Beat minima and strobe | 37 / 660 stationary excursions, 30 / 655 near minima, 466 / 924 coordinated ±5 c holds | No new stationary errors or coordinated losses. Check 792 fixed traces, four native phase tracks, Basic and Pro fallback velocities, and all 144 active interruption cases. |

These are proposed engineering targets. A lower excursion count alone cannot justify a change. If a candidate helps reversal timing but harms genuine tuning or unchanged-note stability, keep the previous behavior and isolate the failing branch. Publish negative results. A timing-only improvement may ship as a development step if all protections hold. Defer an unverified settling change.

## Build and scope

Keep versionCode 19. When implementation starts, use versionName 0.1.1-dev3 and the corresponding in-app badge. Retain the single 0.1.0 history entry. Keep POLY, public settings, Android configuration, microphone sensitivity profiles and the response selector unchanged. Continue to separate the app and the English Dev kit. Run the historical host tests, sanitizer probes, a quiet-host CPU comparison and the display harness. Record SDK and device coverage explicitly. Hardware response and visible ring stability require a real Android check.

Log late blank and upper partial behavior separately. The existing 306 supported gaps and 37 supported upper runs involve earlier detection stages. Investigate those as the next independent change, with simultaneous genuine octave transitions as controls.

## Frozen additional motion roster

This list is new to the selected controlled movement panels. Its recordings may already have been used in the full natural detection bank. It is not an independent collection of new recordings. The 43 excerpts have 43 distinct upstream file digests and 43 distinct excerpt digests. Each excerpt hash was checked against the expanded catalog. No output metric was used to rank candidates.

The selection excludes the 504 upstream file hashes from the 0.1.0 recorded short and long motion manifests, dev1 travel plan, both dev2 reversal plans and the dev2 natural clips with changed output. It accepts unflagged clips with at least 1,198 ms available. There is no filter on distance from equal temperament. It balances instrument and note combinations, instrument, register and source within each family. The free-reed family has one remaining eligible upstream recording. The other seven families contribute six each. The result is intentionally unbalanced. Report the free-reed observation individually.

Resolve the IDs in the expanded audio catalog. The following CSV uses UTF-8, LF and a final newline. Its SHA-256 digest is `622df036e4943f8e0a15427a7cdce112cb90f3191a56114cb4907626beaf73ca`.

~~~csv
family,id,upstream_sha256
Bowed,iowa_bass_arco_ff_sulc_c1,4cb18629ead44ff8c1dabe0d39a5c1f4394b3e6058a17f5a3d0b9610cc0fbad2
Bowed,orch_violaensspic_052_v2_bb1336,bb1336173a9640ffc6cc18ca4a18b7eeeb8d9128978e3ab337a863ac35a04d3b
Bowed,orch_sviolinvib_088_p_f1f0f8,f1f0f8062eda1af6147852bf61b39e6b8734d4b0236737810c9d660297a34f0c
Bowed,ext_psalteryarco_070_ab51b088,e3538b10f32200b70e4fdeb60eea57d395109b5a080181c2cb7cfde6c0b772bb
Bowed,iowa_cello_arco_ff_sulc_g2,b8cbe58286b6f61f6763cdc91fb36df979f8525b81c4dd35bb639a856546d9be
Bowed,iowa_violin_arco_ff_sule_b6,8eefcbfb37b1a55cfa49c939024ca21df1bbfd74e7e8af8312afd5f83e70813c
Brass,orch_fhornsus_036_v2_23b444,23b4446037378ea0145019a6f9902101e690c82d68e603d8070bec6fc6f3df1f
Brass,iowa_tuba_ff_c3,c8128c624dd162b6cbd51d8ceda62d8f72003c13c85dae0fe57f64f8dbe926dc
Brass,orch_trumpetharmonmutesus_058_v1_61771f,61771fba9b5704bdbfbd5752c7516746d03bfadddcf719c8f4360b552d239a4c
Brass,orch_trombonesus_053_v2_9d4d0e,9d4d0eeef23a823416724e150deebb141f85d5ff1a90226e947bc4ba13c00597
Brass,iowa_horn_ff_e2,a2e02b0c705823887e31b649fe9d304173053b70ade817a3ac50318c6cd81502
Brass,iowa_tuba_ff_c2,af51c37abab6866c1ada54b1de776c8169e5868fbdfe2aece7b222b8444d144f
Free reed,plk_acc_050_002,47a5c2e7cc5591980f5a5436a79ea0c6a39c60d6a1deecc7fca29601e07605ba
Organ,orch_organloud_042_loud_03e8a7,03e8a7f44599f0df9975566fff56ece53990d61851f9051f264fa6506f1e075e
Organ,orch_organquiet_051_quiet_eb92c5,eb92c50999e9a117939de73e74b263730b66eadbdb868f67b9bd89681ed8f113
Organ,orch_organquiet_057_quiet_c39ec6,c39ec6c7e26dee6a3661e54a96c4a2a04bce08130864244458a7db1b627b3c93
Organ,orch_organloud_045_loud_d0c1af,d0c1af924435e9b9c31801888e3f3f62b14f05c0d29dc2b5c69b1d700105fad3
Organ,orch_organloud_075_loud_cd5305,cd5305ad957832c8f87d3676ba3fe47751de3817a793d676362438509a415268
Organ,orch_organquiet_054_quiet_3afa6c,3afa6caad64d5ef3c527b8bc4c22b7a0c55bc5dfaa6701c8b2b98c53de5876ae
Piano,meta_078_1,92888da4e82c77365770451e62931d9677e54661ca3f739c955148629cbbb164
Piano,iowa_piano_mf_eb7,e5e36497b19442ef94ce7fbe29f4067c7e70a3f0d73f57efd229996e8be9843c
Piano,kw_030_L,5b1dc3ef99433e0f9fa37f2da57d3cad121358cc21894a78ecfb13eb2c81ad1e
Piano,meta_087_3,bc547ca3a25a6d9b766679ea458cc5fc03dab3f9aacbc47915fd211886186da2
Piano,iowa_piano_pp_c8,7455c023a74f26e6feb71616b94253fc1cad98529b365aca791b41794589e942
Piano,kw_048_H,9cc9ac393a70282d5dedc97dd886794bbc3118a752fdc400da3763027488fcd2
Pitched percussion,ext_handchimes_080_5e7848f0,e52f03ab7ccd2227581e913f6822f225b8973eec4cc48feb917bae91b3de9c59
Pitched percussion,plk_gla_086_049,40c3ddfe7a4fbdf51f3087eaa77219c2d927a7128074166609f745b376f120f9
Pitched percussion,orch_marimba_065_loud_379e74,379e749add43b12959fae06cc272f1871899cc05460faf41ead77b93e5d01843
Pitched percussion,ext_kalimba_049_9a229e9a,b83ae7fbeec7691e6b6dbfe3c753bca1e21dc79cc7b3379b2d3756e55846e400
Pitched percussion,plk_han_062_009,8b4a0d189eae5ad3757881e7acdded8e39bf9c4d3af4f17dab5fd8aae52d6141
Pitched percussion,orch_xylophone_079_ff_f7e72d,f7e72d629db9b1f7d37b050cc1abf18bbde9629d616c91647d7abe5d7fb249b8
Plucked,plk_cg_064_020,b8882fbba2b6a9d0cbae02867be4273aa8f0fddd00bc6f3d993dff6c77997246
Plucked,iowa_bass_pizz_ff_sule_f1,e0696d936b03e76595b10cdc8954191fbba0389bd8213a39977bdea8da7a08c2
Plucked,orch_celloenspizz_067_v2_6c2baf,6c2baf71b5fd733bc8c86e7eed625f3eefae85dedd7952f0d1e9fd812c75347a
Plucked,plk_bas_033_018,2addffa45abc40373e2e878d1385b4a06673b99c61e845f82d74571e4f77eb35
Plucked,ext_dantranh_054_bf77769c,45685d2f39a01531bdc16182fe7658ff8737a602ed3f1f8b53f7ff02dc00800a
Plucked,iop_guitar_pp_sule_e2b2_stereo_043,628f5c98f43ec360ad1d7ac7730a190ed2d4ecdfb4488f46a0647fbd2f5b5950
Woodwind,ext_bassrecorder_058_0c80ec81,885836e9a0d137dffec9a2433248d8f122e4a179428b29fee5c5271cc95ac1e4
Woodwind,orch_flutesusnv_084_v2_7c9414,7c9414267bade75f432e38aa893edea9fb7146b5b1b3e0ae1f97a475fa89db0f
Woodwind,iowa_flute_nonvib_ff_db7,7a415abb82265c4ca30117cd5436e2c5ea4f86f88861e15a30d3237ac402003e
Woodwind,plk_oca_081_009,05fe2fb65191514dbda54de159c733d53f87433df3925b71620363408c6153b5
Woodwind,iowa_flute_vib_ff_e6,546bc485acbd49278f79ce24255ac3d9ea1b6dfea710e1a36b2d8bfe9765b23d
Woodwind,ext_tenorrecorder_070_d6d17afd,dd6419abb51fc064d8b8d0bb22131d7fdc47f41d68f1525ccd32513517a5775d
~~~
