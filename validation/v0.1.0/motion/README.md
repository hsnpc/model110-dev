# MONO reversal and settling checks

The extra catch-up step in `mono/strobe.cpp` uses two adjacent stable phase estimates and a comparison with seven hops earlier. A vibrato extremum can look stable over these windows. In v0.1.0, if the proposed correction opposes the current filtered velocity and one hop of that velocity exceeds one fifth of the proposed correction, the ordinary tracker handles that observation. The optional acceleration can become available again on the next hop. This changes no note acquisition or noise thresholds, adds no timer and does not force an existing catch-up interval to cancel.

## Study design

The short panel contains 738 time-warped tuning turns from 82 recorded sounds in two microphone configurations. It uses each build's corresponding time-mapped control. The long panel covers 96 recordings spanning eight instrument families, 36 calibrated sources, three microphone configurations and seven paths. Five moving paths and two stationary controls give 2,772 streams. The long scores keep the frozen pre-v0.0.18 guide used in the original v0.0.18 comparison. The 1,440 long movements from recorded sounds are transformed recordings, not independent human tuning performances.

An endpoint match requires three consecutive estimates within one quarter of the travel, capped at one cent. Strict holds also require at least 90 percent occupancy including all three final samples. Fixed 1- and 5-cent holds are separate measures. The long window covers 100–600 ms after the stop. The short windows contain 8–20 observations. Time values refer to the third matching observation. A stable endpoint is a stronger claim than an early first match.

The original v0.0.18 portable build was recompiled and replayed first. Its 2,772 long stream fingerprints and 738 short trial rows reproduced the archived controls exactly. Matching checks include the full PCM hash for every scored trial. A different archive hash from previous builds can result from object filenames or placement.

## Selection limits

A stricter alternative requiring close spectral agreement and a direction check disturbed a valid three-cent felt-upright adjustment in all three modes. A second spectral-ratio rule was too restrictive on calibrated changes. The retained rule only limits the added update against existing velocity. Candidate selection included 16 recordings or generated signals from earlier regressions and transitions. The follow-up replay is a regression comparison and cannot independently establish a population-wide improvement.

## One reversal in detail

The Standard microphone replay of the vibrato bassoon with a one-cent reversal now reaches the third consecutive quarter-cent match at 288.42 ms after the stop, 166.83 ms earlier. The 21-sample occupancy rose from 10 to 13. This does not satisfy the strict hold condition. Agreement in the first 100 ms worsened, including an increase in absolute error from 1.17 to 1.79 cents at 2.42 ms. At 312 ms the track is again outside the quarter-cent tolerance. See [the individual samples](bassoon.csv). The case uses a time-warped recording whose reference is estimated from the same source.

Use [summary.csv](summary.csv) for the paired totals and [changes.csv](changes.csv) for individual score and timing changes. [Long stream changes](long-stream-changes.csv) also include numerical differences that leave classification unchanged. [Build identities](identities.csv) refer to the portable replay only. The static archive uses different object names from builds made with the historical packaging script. The source fingerprint of `mono/strobe.cpp` is `076898ea42579623e74680d30a1fa41b8adbeff73d63dd685110d76a99bde593`.

## Paired release results

Four of 2,772 long output streams differed, representing two original recordings. The other 2,768 streams matched byte for byte. The 738 short trials and decompressed frame tables were identical across builds. This leaves the hand chime reversal and earlier short-window regressions unresolved.

| Metric | v0.0.18 | v0.1.0 |
|---|---:|---:|
| Long recorded strict holds / 1,440 | 231 | 231 |
| Long recorded one-cent holds | 483 | 483 |
| Long recorded five-cent holds | 874 | 874 |
| Within scaled tolerance on 30,240 long recorded endpoint observations | 12,659 | 12,665 |
| Calibrated strict holds / 540 | 340 | 340 |
| Short recorded strict holds / 738 | 82 | 82 |
| Short recorded three-hit matches | 394 | 394 |

The second source was a clarinet recording moved three cents through an amplitude minimum. Each of its three profiles gained one endpoint sample, from 20 to 21. The maximum absolute Standard error in the endpoint window fell from 0.814 to 0.462 cents [in this example](clarinet.csv). No matched hold was lost. The measured gain is small and specific to the tested inputs. No Android display timing or human tuning improvement can be inferred here.
