# MONO partial weighting and recorded settling

Run from the root of this dev package. Set AUDIO to the external real recording bank, APP4 and APP5 to the two Android source roots, and CORE4 and CORE5 to the corresponding host archives. WORK must be a new absolute scratch path. Use the host compiler and Python environment indicated in the main report. The original probe and recordings are unchanged.

```sh
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
T="$PWD/tests/v0.1.1-dev5/real"
R="$WORK/results"
mkdir -p "$R"
capture() {
    run="$WORK/$1"
    python3 tests/release18/motion/panel.py --app "$2" --core "$3" --audio "$AUDIO" \
        --out "$run/long" --scratch "$run/traces" --workers 2
    python3 "$T/bass.py" --app "$2" --core "$3" --blind --out "$run/bass.csv"
    python3 "$T/swells.py" --app "$2" --core "$3" --out "$run/split.csv"
}
capture dev4 "$APP4" "$CORE4"
capture dev5 "$APP5" "$CORE5"
python3 "$T/audit.py" --base "$WORK/dev4" --candidate "$WORK/dev5" --audio "$AUDIO" --out "$R"
python3 "$T/reflection.py" --base "$WORK/dev4" --app4 "$APP4" --core4 "$CORE4" \
    --app5 "$APP5" --core5 "$CORE5" --audio "$AUDIO" --work "$WORK/reflection" --out "$R"
python3 "$T/statistics_real.py" --out "$R"
python3 "$T/transitions.py" --base "$WORK/dev4" --candidate "$WORK/dev5" --out "$R/intervals.csv"
python3 "$T/filter.py" --app "$APP4" --core "$CORE4" --base "$WORK/dev4" \
    --audio "$AUDIO" --out "$R"
python3 "$T/bass.py" --base "$WORK/dev4/bass.csv" --candidate "$WORK/dev5/bass.csv" --out "$R/bass.csv"
python3 "$T/swells.py" --base "$WORK/dev4/split.csv" --candidate "$WORK/dev5/split.csv" --out "$R/split.csv"
python3 "$T/totals.py" --out "$R"
```

## Recorded movement

The dev4 source selection, input preparation and [long stop rules](../../v0.1.1-dev4/settle/README.md) still apply. The waveform hashes must agree. The reference manifest is pinned and every dev4 movement must reproduce its historical scores. `audit.py` without `--candidate` verifies the baseline. The output digests are reconstructed from every archived sample row. The field comparison requires equality outside the published pitch column of the old driver.

- `cases.csv` covers all movements scored against the frozen control and the source spectrum. The real recordings also have a comparison against their own version's unturned response. Only the frozen control defines the main cohort. `deltas.csv` records changed movement metrics as dev5 minus dev4.
- `fixed-time.csv` holds all 811 historically eligible real movements at their dev4 arrival times. Missing readings break a run of misses and are counted separately in the valid columns. A strict departure means three consecutive valid misses outside the smaller of ±1 cent or ±25% of the imposed turn. The one- and five-cent tests start at strict confirmation too.
- `peaks.csv` compares relative movements from strict arrival to the largest subsequent paired error at the original dev4 timestamps. A newly failing trial gets a dev5 anchor. For the independent same-order guide, the analysis uses matching partial indices in short and long centered offline windows. The guide requires two agreeing orders in a strict majority of width-consistent orders. The lag columns shift both windows one, two and three callbacks earlier, roughly 24, 48 and 71 ms. A blank means insufficient support. The delays are sensitivity checks. No per-trial choice of best delay is used in scoring. `orders.csv` gives the unshifted constituents.
- `filter.py` instruments the dev4 filter in a temporary copy. The host archive must use core_20.o for mono/strobe.cpp. All 110 failing movements and 73 distinct controls must reproduce their public output hashes. The observer compares the ordinary output to the public pitch within 0.00001 cent. It records the relative motion of the candidate, median, lock-in phase estimate where valid, fused observation and filter from first confirmation to peak. Missing filter values are left blank. Flags and velocity are sampled at the peak.
- `frames.csv` covers every changed public pitch. `handoffs.csv` follows each contiguous sequence of differences through up to four subsequent callbacks. These positions describe differences between builds. `intervals.csv` lists each affected movement and interval separately. It disaggregates the first 100 ms, the historical window, and any other changes. Arrival, hold, strict departure and terminal columns always describe the full historical window. Count those fields once per movement. `intervals-steps.csv` compares every adjacent tracked same-target step with a changed endpoint under either build. Entry and exit refer to the first changed reading and first shared reading after each run.

## Opposite turns

The reflection panel was added after the first candidate because all affected recordings in the historical panel happened to have a negative net turn. It reuses all 96 recordings, sample clocks, amplitude profiles, phases, input offsets and A4 references. Only the sign of the pitch movement is reversed. There are 1,440 additional movements, again 180 per family, with 576 repeated controls. Their dry PCM and public stream hashes must agree with dev4. These data test direction on known sources. Do not pool their counts with the original cohort.

The script writes reflection.csv with one row per path and profile. Drop dry and fixed paths when evaluating movement. The first motion and midpoint fields use the older long-panel score. Each requires three consecutive readings at 20% or 50% of the last leg with a usable paired control. On a reversal the preceding direction must be established first. Negative elapsed times do not qualify. The fixed and spectrum score groups use the same stopping and eligibility rules as the historical panel. If outputs differ, the report includes changed readings in reflection-frames.csv, adjacent steps in reflection-steps.csv and release checks in reflection-handoffs.csv. In reflection-summary.csv, up and down counts refer to the numerical difference for that specific score. Rising and Falling group on the sign of the final turn. The time deltas are paired on trials where both builds reached the threshold. For an existing scratch capture, append `--compare-only` to skip native replay. With an existing dev4 capture in the specified work directory, adding `--candidate-only` replays just dev5 and then checks both captures.

## Stationary companions and weak bass

The independent companion panel uses 12 continuously sampled pitches, with both signs of a constant 8–18 cent offset at 44.1 and 48 kHz. Each combination runs under Standard, Pro Strong and Basic. A companion on 1f, 2f or 4f–8f swells twice against a steady series. No source changes pitch. The score window spans 300 to 1,660 ms after onset. Count all scheduled and voiced observations, the sum of absolute errors from the main source, observations beyond one and five cents, distance outside the interval spanned by both sources, and successive voiced steps over one and five cents. The interval measure does not assume that a listener hears only the main component. A second, post-hoc window includes every reading from 300 ms to the end, to cover late changes beyond the original score horizon. The extended score adds a main-source error count over 50 cents. Readings within 50 cents of twice and three times the main frequency are counted separately. See split-extended.csv. The script writes split-frames.csv only if public pitches differ. `changed` and `max_change` cover the entire stream.

The 216 weak-bass trials reuse the dev4 blind seeds. That seed set was already evaluated during dev4. The original stationary, turn, split and dip definitions and score windows apply. The totals table aggregates observations except for the weak-bass peak, which takes the maximum over trials, and the adjacent-step summaries, which are labeled by statistic. The two stationary panels have different constructions and denominators.

## Direction checks

After both movement panels are scored, totals.py also emits direction-pairs.csv and directions.csv. The match is by exact source ID, path and profile. Use the original signed amount to distinguish which input was mirrored. Arrivals and holds are measured for all 1,440 pairs. Departure statistics in this file require both signs of a movement to be eligible, and exclude movements for which only one side confirmed or had usable follow-up. Do not compare the paired denominator directly with either individual panel. Profiles of one source are repeated measures.

## Intermediate comparisons

The temporary A build takes the expiry block alone, excluding the cycle-entry adjustment and partial balancing. B adds the partial balancing alone. AD takes both cycle changes and excludes the partial balancing. Each uses the dev4 archive with the settling object replaced at core_29.o. Source extraction assumes these two project layouts. The archived initial candidate used wider partial-adjustment conditions. The final B run uses the final tightened conditions. Commands for the intermediate long captures follow.

```sh
for stage in A B AD
do
    python3 "$T/stages.py" "$stage" --app4 "$APP4" --app5 "$APP5" --core4 "$CORE4" --out "$WORK/$stage"
done
for stage in A B
do
    run="$WORK/$stage"
    python3 tests/release18/motion/panel.py --app "$APP4" --core "$run/core.a" --audio "$AUDIO" \
        --out "$run/long" --scratch "$run/traces" --workers 2
done
python3 "$T/ablation.py" "$R/ablation.csv" "$WORK/dev4" "$WORK/A" "$WORK/B" "$WORK/dev5"
python3 "$T/reflected_stages.py" --app "$APP4" --expiry "$WORK/A/core.a" --entry "$WORK/AD/core.a" \
    --partials "$WORK/B/core.a" --audio "$AUDIO" --out "$R"
```

The final stage command runs only the mirrored movements for which dev4 and dev5 differed. It needs reflection.csv from the main comparison. The main two-build report does not require intermediate captures.

## Reviewing the initial partial adjustments

The initial candidate is a separate comparison. Apply [the pilot patch](../pilot.diff) to a fresh copy of the final app, rebuild that host core and repeat the long and companion commands with the pilot as dev5 in a separate directory. Both the movement and stationary comparison should have written changed frames in the pilot result directory. Set PILOT_RESULTS to that directory. To read the dev4 tracking state at each of those callbacks, run the following command. Append `--all` to verify output hashes for all 2,772 instrumented long replays. The default verifies only the affected replays.

```sh
python3 "$T/evidence.py" --app "$APP4" --core "$CORE4" --audio "$AUDIO" \
    --base "$WORK/dev4" --split "$WORK/dev4/split.csv" --out "$PILOT_RESULTS"
```

The observer records the candidate gap, velocity, stretch, slope estimates for 1f and per-order state relative to the ordinary output. Gap is in cents before stretch removal. The single-hop PCM slope estimate applies to the bright-companion rule. Low fundamental frequencies require longer physical windows and use order tracking instead. The timestamp is relative to the turn's end in the long panel and relative to onset for a stationary companion. Callback numbers start at zero.
