# MONO device trace for 0.0.13

The Debug build can correlate the worker, JNI polling, WebView decision and canvas draw on a phone. Capture is off at launch. Release leaves out the native recorder and Java command dispatch. There is no diagnostic control on the tuner screen.

## Capture a short reproduction

Install the Debug variant from Android Studio. Open the tuner, allow microphone access and select MONO. For an initial comparison use Pro, MIC, A4 = 440 Hz and Standard, then repeat separately with Strong if relevant. Keep the activity open. On an authorized development computer run the first command, play the passage and run the second command promptly. The third command runs on the computer from this directory.

```sh
adb shell dumpsys activity activity com.model110.tuner/.MainActivity model110-start
adb shell dumpsys activity activity com.model110.tuner/.MainActivity model110-dump > take.txt
python3 inspect_trace.py take.txt --csv take.csv --near-hz 260.24 --cents 10
```

Look for `MODEL110 started` before playing. Run one 5–15 second take per route and suppression mode. Dump stops capture, returns a snapshot and clears the in-memory buffer. Start replaces any existing session. To cancel without exporting, run the following command.

```sh
adb shell dumpsys activity activity com.model110.tuner/.MainActivity model110-clear
```

A session holds the most recent 4,096 events. At approximately 42 hops/s and four events per hop that covers about 24 seconds. The header counts overwritten events. The app retains no audio, device names or audio files in the trace. The app does not write logs to disk or send them to a service. Shell redirection creates the local text file on the development computer. The Android wrapper around the numeric table may include system information. Review the extracted CSV before sharing. Destroying the WebView clears capture.

## First-band diagnostics

On WebView rows, `accepted_seq` identifies the most recently accepted active pitch. It can differ from the polled `seq` during confirmation and display hold. Use the P row with that accepted sequence to look up harmonic confidence, frequency and target within the same uninterrupted session.

On an R row, `band1_source` is 1 for tracked 1f, 2 for the main display fallback and 0 for no native first-band update. The signed `band1_bps` is the first band speed in bars per second after taper and speed limiting. A stationary band may have a valid source. This is the submitted motion, before display compositing. Compare direction with `readout_c` and `display_c` only after checking target changes, distinct partial tuning and the accepted sequence. The Debug bridge carries these fields with its existing receipt. It makes no additional callback.

## Reading the stages

| Stage | Meaning | Values to inspect |
|---|---|---|
| P | Worker chose a frame for publication, immediately before the sequence lock write | Input and center sample, pitch, target, cents, clarity, partial frequencies h1–h4, confidences c1–c4 |
| H | Worker held a previously unread tracked frame instead of publishing the incoming missing frame | Sequence and fields of the withheld frame |
| J | A fresh MONO frame reached the JNI JSON serializer | Sequence, input sample, Hz |
| A | WebView accepted the pitch | Target and cent value after display clamping |
| D | Note change awaits confirmation | Previous display state |
| M | Missing or ambiguous pitch | A previous readout can remain visible during the hold |
| B | Muted frame | Inactive observation |
| R | First completed canvas draw for this polled frame | Pro readout model Hz, display cents and readout cents |

The native `us` clock measures microseconds since trace start, including WebView receipts. `js_ms` uses the WebView performance clock. Compare deltas within each clock. The JNI bridge can affect timing, especially under load. The R event is a submitted canvas draw, with no measurement of compositor presentation or panel refresh. Only the first draw after each poll is observed. Pro readout Hz is recorded before decimal formatting. Basic has no equivalent numeric Hz field on screen.

On P/H, status is −1 for muted, 0 for missing, 1 for tracked and 2 for ambiguous. On WebView rows, status 1 means the signal is active. Unused numeric columns are zero. Device is the Oboe stream device ID, which may be unspecified. Rate is the negotiated stream sample rate. Gain is the latest linear gain observed at worker batch start. The queue count includes the in-flight batch. Dropped samples count input-ring overflow cumulatively. Overwritten trace records, skipped JNI sequences and audio overflow are separate events.

Use one uninterrupted stream per comparison. Worker sequence numbers and input position restart on reset. The parser joins by sequence within observed reset boundaries. The first and last records can be incomplete if the buffer wraps or capture stops mid-hop. No-poll intervals do not generate J events. The host summary computes latency only for matched stages.

For a suspected 260.24 Hz plateau, compare changing P/J values against decision codes and R values. Check whether the Pro readout cadence explains short repeated values. For C8, inspect the observed upper line in P, any unread holds and the next J/A/R sequence. A missing publication, a delayed poll, note debounce and a held reading need different explanations. The optional guide count describes proximity to a frequency and does not label a correct note.

## Host checks

From this directory, run the following with Python 3, Node, a Java compiler accessible via the Java launcher, g++ and nm.

```sh
python3 check.py /path/to/InstrumentTuner110_Android
```

Checks compile the real transport and extracted JSON serializer with tracing on and off, exercise the ring and CSV extraction, compile the Java trace block against an Activity stub and run WebView acceptance plus the post-draw observer in Node. Android-specific route behavior, dumpsys argument forwarding, WebView JNI calls and actual presentation timing require a phone. The historical videos predate this instrumentation and cannot supply these records.
