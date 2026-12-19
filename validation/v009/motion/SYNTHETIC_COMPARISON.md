# Expanded synthetic comparison, v0.0.8 and selected candidate E

The selected candidate archive has SHA-256 `be22b083bbc3a8fd66cf22ad3b295e24cb6afc7e76f033176351d5df83ef6484`. It adds a narrow, independently corroborated correction for a stalled continuing-note output. This correction does not alter the synthetic results described below. The shared candidate work was selected primarily to improve reproducible stalls in the field recordings. Unchanged results are safety evidence for this test panel; they do not demonstrate faster synthetic fine tuning.

## 546-case primary synthetic motion suite

The decompressed v0.0.8 and selected-candidate frame CSVs match byte for byte at the recorded trace precision. Consequently the published MONO pitch, selected target, RMS, clarity, availability, measured values, confidence and native phase on all four harmonic rings remain unchanged on this exact matrix. The conditional median crossing and settlement times, counts and stationary/valley errors remain unchanged.

See `synthetic008`, `synthetic009` and `compare`. Compare results contain every individual case and each ring result. User-visible UI latency and actual allocation/clock performance on Android are outside this host test.

The still controls contain both explicitly fixed carriers and mixtures of two fixed physical sources. The latter can legitimately yield two possible source frequencies. Their midpoint-reference errors are diagnostic measures of mixture-induced movement. The earlier D algorithm triggered false tuning adjustment on one of these source combinations in both modes. It was rejected on this evidence. The new candidate keeps the stricter independent partial-motion requirement for correction startup. See `rejected-d/README.md` for the failed experiment and preserved trace.

## 60-case independent stationary beat holdout

The holdout's fixed grid was selected after discovering the D regression but before replaying either version on the new waveforms. It covers new unequal levels, phases, spacings and registers. It includes 30 Standard and 30 Strong MIC conditions at 48 kHz.

| Metric | Standard v008 to candidate E | Strong v008 to candidate E |
|---|---:|---:|
| Acquired | 30 to 30 | 30 to 30 |
| Late missing frames | 0 to 0 | 0 to 0 |
| Late estimates more than 50 cents from midpoint | 4 to 4 | 3 to 3 |
| Late estimates more than 200 cents from midpoint | 0 to 0 | 0 to 0 |
| Estimates >0.5 cent beyond either physical source | 324 to 324 | 239 to 239 |
| Worst excursion outside physical source interval | 25.03 to 25.03 cents | 30.87 to 30.87 cents |

All 60 decompressed frame traces match byte for byte at recorded precision. In particular no case shows increased excursion outside the source interval, increased stationary maximum error or a deterioration of any measured harmonic ring value. The substantial existing errors under certain two-source conditions remain. Instantaneous mixed-source phase can exceed both fixed constituent frequencies at a null. These comparisons therefore quantify observed deviations, without treating the midpoint as a universally valid physical pitch.

Full primary and holdout inputs are defined by their immutable deterministic generator scripts under `tests/motion9/synthetic`. The recorded plan and source/archive digests are saved with every run. 

## 32-case two-note successor/overlap supplement

The 32-case successor tests acquire the newer note on 28/32 trials (14/16 each mode), with zero missing frames and 288 large ghost frames in both versions. All decompressed exported frame traces match at recorded precision. This intentionally preserves the unresolved A2-to-D3 common-divisor cases as a separate candidate-selection target for a later engine change.
