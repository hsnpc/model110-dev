# Transfer replay for 0.1.1-dev8

Use the Linux host toolchain specified by the main validation kit. The scripts require Bash, Python 3.10 or newer, NumPy, SciPy, SoundFile, g++ and the separate expanded instrument bank. Native replays use the production portable MONO core with its matching Android C++ headers. The dev6 core in the sensitivity test uses compatible headers from the paired builds.

~~~bash
# Use absolute paths. APP7 and APP8 contain app/src/main/cpp.
export APP7=/path/to/dev7/InstrumentTuner110_Android
export APP8=/path/to/dev8/InstrumentTuner110_Android
export CORE6=/path/to/dev6/native/core.a
export CORE7=/path/to/dev7/native/core.a
export CORE8=/path/to/dev8/native/core.a
export PRIMARY=/path/to/dev7/panel
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export WORK=/path/to/empty/transfer-scratch
export OUT=/path/to/empty/transfer-results
export JOBS=2
R=tests/v0.1.1-dev8/transfer/replay.sh
bash "$R" baseline-crests base
bash "$R" crests candidate score levels
~~~

Start from the Dev root. PRIMARY must contain the dev7 long/inputs.csv from tests/release18/motion/panel.py. A single call with no stage arguments runs all capture, scoring and verification steps. The final verification compares the measured builds to the supplied cores. Choose a fresh WORK and OUT for each independent experiment. The timing screen caches complete replay packets under WORK/crest by core and driver digest, rate, reference, profiles and PCM digests. Generated PCM and executable files belong in scratch only. Compare numeric values and unpacked tables across toolchain versions.

## New sensitivity tests

**Callback alignment.** crest.py extends the dev7 pair of ocarina and chromatic harmonica excerpts to 27 start offsets per sample rate. Each of the nine original alignments is mapped to every third position, with the original aggregate and observation counts verified against the dev7 archive per stream. The remaining 18 positions are a separate cohort. Use two sample rates, three profiles, dry control, turn, vibrato and vibrato with turn. The scored observations lie between 185 and 960 ms from onset with support within 50 cents in all builds. Instantaneous error compares each callback with the time-mapped dev6 dry output plus the imposed pitch trajectory. The fixed comparison is needed to reproduce the dev7 regression measure. A stable dry control can still carry instrument drift or estimation error.

The crest tables also show absolute changes over five cents and step residuals over five cents after subtracting the reference change. Raw steps can include true motion. The delay sweep retains the same observations throughout and compares each estimate with the trajectory sampled at the callback, then one half, one, one and a half, or two hops earlier. The center row removes the imposed vibrato from the endpoint reference and retains the mapped pitch drift of the dry control. These alternatives describe timing and stability tradeoffs. They are excluded from the original score.

**Additional recordings.** sources.py takes all remaining catalog clips named Harp or Ocarina with at least 1,198 ms available, nominal offset below 25 cents in magnitude and no review flag, after excluding source hashes from seven prior inventories listed in select(). Full-bank tests can still have seen these sources. The 22 files each receive two fixed schedules whose amplitude, direction, alignment, reference and modulation are determined by index. Each schedule covers six paths and three modes under the dev3 historical protocol. The two sample rates use different schedules and cannot isolate a rate effect.

The primary guide is the dev7 dry response mapped to the source clock. The partial guide comes from the offline harmonic comparison. Coarse errors and missing output are retained. On turning vibrato and beat inputs, the control columns compare the imposed center shift with a corresponding dev7 vibrato-only or beat-only control on the source clock. The latter permits the interval between components. These additional columns are repeated across guide rows. For plain turns, arrivals require a run of three readings in the strict band after the 565 ms stop. The historical departure statistic also counts a later run of unsupported readings. The long-turn comparison uses a different rule.

The turn-coverage table keeps every scheduled callback from 185 to 960 ms after onset and separately reports the late window from 665 to 960 ms. Both intervals exclude the upper endpoint. The coarse column uses the catalog pitch plus the imposed turn with a 50-cent tolerance. The supported column requires an available offline pitch within 50 cents of the source grid. Missing_supported and coarse_supported intersect their respective masks with that support. Over50_spectral counts estimates more than 50 cents from the supported offline trajectory. The last pitch, imposed displacement and offline estimate use the rendered nominal as zero. A coarse error can come from following the wrong leg of a reversal. An absent estimate in a fading tail can coincide with an unavailable reference.

**Additional recorder sources.** recorders.py takes all remaining bass and alto recorder recordings after excluding the seven inventories above, the 0.1.0 recorded movement panel and dev1 pitch travel roster. This yields 34 distinct recordings, each with two controls and five long-turn paths in three modes. The envelope-dip path uses its matched dip control. The reference pitch varies independently of the recording speed. The fixed score uses the mapped dev7 control and the additional reference uses spectral support. Follow-up is from 100 to 600 ms after each turn and uses the same departure and terminal rules as the primary comparison. The extra source selection was motivated by dev7 recorder failures. These recordings were already available to the wider bank.

## Retained panels

- The mirrored replay uses the same 96 recorded inputs, nominal pitch, onset offset and reference as the primary replay, with signs reversed. Each of the three settings receives two controls and five movements. The original frozen control from v0.0.17 is retained here. The two temporary mirrored directories dev5 and dev6 are scorer slots for dev7 and dev8.
- The eight 32-slot schedules use the established dev4 through dev7 rosters. Both rates, all instrument families and three settings are represented. Every schedule uses dry, plain turn, shaped control and shaped turn. Shaping is either a dip or a vibrato release. The longer endpoints use slowed recordings. Fixed is based on dev7 controls, own uses each build's controls and partial uses the spectral guide.
- The 147 historical schedule rows cover 43 recordings rendered twice and 61 free-reed clips rendered once. One accordion recording overlaps the two subsets for a total of 103 unique recordings. These 2,646 streams include both single and mixed carriers. The three-version plateau script uses dev7 twice and dev8 once for 48 streams. The duplicate execution must agree exactly.
- clock.py fixes the dev7 arrival callback and preserves follow-up eligibility to avoid gains from delayed arrival. The early windows between zero and 250 ms overlap the settling evaluation. The latter starts 100 ms after the imposed movement ends and stops at 600 ms for mirrored turns or 500 ms for scheduled turns. The tolerance is the smaller of one cent and one quarter of the imposed displacement. A departure requires three consecutive supported readings outside the band.
- compact.py remaps historic version labels, checks all baseline stream hashes against the dev7 validation package and exports comparable rows. Historical and scheduled comparisons keep their original denominators and reference definitions. Historical metric names append the single build number. For example, hold57 and hold58 count five-cent holds under dev7 and dev8 respectively. outliers.py shows independent partial evidence for large departures on the additional schedule pair.

Scores across alignments, paths and profiles share recordings. They do not represent independent users or recording sessions.

## Post-hoc gain and gate diagnostics

The optional levels stage repeats the plain turn at each original setting on F2 and G3 harp, five high harp sources from D6 to D7 and E6 ocarina. This diagnostic selection follows observed errors. Keep it separate from the main comparisons. There are 48 original trials and 96 adjusted trials per build. Requested gains are +12 and +24 dB relative to the quiet historical renderer. For every stream the measured peak times the maximum microphone pre-gain of 15.5 stays at or below 0.681. Actual gain is reduced as needed to enforce that bound. The original 0 dB streams must match the paired source panel.

The script compiles three additional translation units in scratch for a dev8 observer. It requires every public output including full-precision pitches to match the unchanged dev8 build byte for byte. Each row in the compressed gate table reports one tick from onset. The summary uses [185, 960) ms. A tracked reading can still be far from the reference. Only silent callbacks receive a reason code.

- rms means analysis.cpp returned because post-gain RMS was below the effective threshold. The engine adapts this threshold when entering or leaving a voiced state.
- settling denotes initial noise estimation in mono_engine.cpp. weak_sustain marks the low musical energy return when an existing lock lacks sufficient support.
- no_candidates means there was no valid candidate entering the pitch tracker. hmm_unvoiced means the tracker saw at least one valid candidate and returned no winner. These are observations at the decision boundary. Identifying why a particular candidate failed earlier filters requires a deeper trace.

The offline guide uses the same time-mapped partial estimate as the main source comparison. Near silence, a partial estimate alone does not establish audibility. Increasing the rendered level changes all components, including background sound.
