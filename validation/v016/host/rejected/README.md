# Rejected candidate 93e11aa0

This development build produced two regressions on the original portable Gemini tests. The files here are diagnostic records and do not count toward the final release. The complete test output and native source hashes are in [results.json](results.json).

- The upper piano attack test acquired all 192 targets. A lower 850–1,140 Hz knock also appeared at least once in 67 of 96 Standard trials and 57 of 96 Strong trials. The separate daily matrix shows two affected readings in [the G♯7 test](knock.csv) at 238.833 and 262.667 ms. The candidate briefly returned the 932.33 Hz mechanical component while 3,322 Hz was the intended note.
- The synthetic idle-breath scene returned 77 readings below 75 Hz. A diagnostic replay located them during and immediately after the 52.46 Hz component with its exact second harmonic at 104.92 Hz. The fixture labels this as ambient sound. It is a real pair of harmonic components, so this warning has a different interpretation from an erroneous octave estimate. The two E2 plucks retained 140 and 121 tracked frames.
