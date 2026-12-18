# Initial loss of a correct A4 observation

The fast turn ends at 1400 ms. The fundamental then stays at 438.731 Hz. This trace addresses the initial three-hop loss leading to the 24-hop gap. The release guard is documented in the companion gaptrace.csv.

Both 48 kHz modes at A4 = 440 showed the following sequence.

1. In mono/candidates.cpp, collectSeeds inserts the demodulator carrier before current measured peaks. At frames 95–99, that guide is still 441.256 Hz in Standard and 441.259 Hz in Strong. The independent pre-HMM PLL pitch estimate is already near 438.72 Hz. These two internal frequencies serve different roles.
2. The measured peak is about 10 cents below the retained guide and falls inside the 22-cent duplicate radius. The measured seed can replace a guide missing its fundamental fit only above or at 880 Hz. This exception leaves the A4 guide in place.
3. At frame 97, 1811.8 ms after attack, the primary FFT spacing changes from 5.859 to 2.930 Hz. In dsp/partials.cpp, nearestStiffPeak now admits only a 2.118 Hz downward deviation instead of 3.633 Hz. The measured peak is 2.51–2.53 Hz below the guide. The initial fit loses its 1f and all other harmonic evidence in frames 97–99. The first evidence check in mono/scoring.cpp rejects the seed.
4. The onset flag remains true. Both the initial fit's PLL exception and the later coasting path in mono/persistence.cpp require the flag to be false. No strong competing note or partial surge is present, and the pre-HMM PLL reports 1.0 confidence. At frame 99 the tracker releases the note. The correct seed is available one hop later, while the tail guard remains active for 23 further hops.

For reproduction, run dynamics.py first, then use the following from the same folder.

~~~sh
python3 initial.py --app-root "$APP" --run replay
~~~

Use --core-lib PATH with the same v0.0.6 archive to speed up the build. The script adds logging only to temporary copies of candidates.cpp, scoring.cpp and persistence.cpp. It checks the full post-onset public frame stream against frames.csv.gz at its recorded precision before writing initial.csv. The six rows per mode report the main analysis window identified by bin spacing. The retained and measured columns record the duplicate encounter. The mask column is the initial fit's harmonic bit mask. A zero mask means no qualifying harmonic evidence at that seed. The log identifies the failed checks for this input. Other dropouts may have different causes.

## Isolated causal check

A temporary build extended just the existing measured-peak replacement exception to 420–460 Hz. This narrow test intervention was chosen to isolate the observed collision. It is unsuitable as a production rule. Neither the HMM nor its release guard changed. Every baseline case in gaps.csv showed 24 missing hops after the turn. The same 22 conditions in control.csv each showed zero missing and zero wrong hops after the turn. This result is specific to the A4 test grid. Before broadening the exception, test true overlapping notes, weak fundamentals and octave suppression across registers.

~~~sh
python3 control.py --app-root "$APP" --out replay
~~~
