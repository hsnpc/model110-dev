# Piano reference, 1000032585.mp4

These are provisional acoustic labels for one screen recording. They were produced without using any tuner output. They do not establish key-down times, phone latency, instrument model or the intended tuning curve.

## Reproduction

Use Python 3 and NumPy. In this directory run the commands below, substituting the original recording path. The decoded PCM stays local.

```sh
ffmpeg -v error -i 1000032585.mp4 -vn -ac 1 -ar 48000 -f f32le ../85.f32
python3 reference.py > piano.csv
python3 diag.py > piano_noise.csv
```

## Reading the reference

- Event positions are measured from sample zero in the decoded file. The 10 ms grid comes from a review of spectral growth, followed by a check of partials and chromatic order. The script stores the reviewed onset and MIDI annotations. Running it reproduces the derived estimates on this specific recording. The clock marks early acoustic changes, sometimes preceding a clear pitched line by 20–40 ms. It should not be used as millisecond ground truth.
- The first two sections describe 88 ascending and 88 descending expected positions with two separate C8 attacks at the reversal. The follow-up section contains 148 selected attacks, including repeated notes. A click or thump alone was not labeled as a played note. The absence of an event outside annotated sections does not imply silence.
- The expected ascending A7 at 29.15 s has no defensible pitch measurement. It is uncertain. Ignore its numerical candidate and exclude the row when scoring. The six moderate labels are plausible from context and some spectral evidence. The high labels reflect confidence in note identity, not sub-cent precision. None are independently verified MIDI events.
- The line method measures a local spectral maximum in a short Hann window near the annotated key, refined by parabolic interpolation. The comb method estimates a low-frequency intercept from multiple partials with a quadratic drift in cents. Support counts fitted partials for comb estimates. Cents refer to 12-tone equal temperament at A4 = 440 Hz. The signal is stretched and can contain several local maxima. For example, the strongest line of B7 can vary between strikes. Use these labels to study detection and large pitch errors, not to certify accuracy to a cent.
- In piano_noise.csv, each valid event at or above B6 is measured at 5–125 ms using the same 120 ms Hann window across bands. The expected-pitch band spans −40 to +45 cents around the marked key. The competing low band spans 40 to 320 Hz and the middle band 900 to 1,150 Hz, with upper edges excluded. Positive differences mean the strongest component in that band exceeded the peak near the played pitch. The low-frequency runner-up excludes ±16 Hz around the strongest low line. The decay column compares a ±14 Hz neighborhood of the first peak in the immediately following 120 ms and may include another attack.
- Across 103 usable F7–C8 labels, the low-band peak exceeded the line near the played pitch 103 times and the middle-band peak did so 99 times. Median differences were +15.2 and +7.6 dB. Repeated attacks and reused samples are related observations. These comparisons concern peak heights, not total band energy. They do not establish the physical source of the competing components or establish that an engine selected them.
