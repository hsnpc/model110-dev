# Phone screenshot replay

The eight store previews show the app's WebView interface in two languages at 1080 × 1920. These are local renders, not Android device captures. The app reads host-native frames from synthesized steady notes through a stand-in for the Android audio bridge. The frame source uses the portable C++ core and the JSON serializer extracted from the JNI bridge. No portraits, device frames, promotional captions, system bars, microphone recordings or generated artwork are included.

| Scene | App settings | Input |
|---|---|---|
| 01 | Pro chromatic with all twelve notes shown | F4, +3.3 cents |
| 02 | Basic Smart six-string guitar with octave labels | G3, +0.1 cent |
| 03 | Basic Clip LCD in chromatic mode | A4, 440 Hz |
| 04 | Pro bowed instruments, four-string violin preset picker | A4, +1.7 cents |

Each input has four partials. A4 reference is 440 Hz. The controls remain in their shipping language, including fixed English instrument markings on the Korean UI. All captures use MONO. The app includes a separate POLY mode under development.

The archived images were captured with Qt WebEngine (Chromium 83) offscreen. The capture environment mapped generic system fonts to Roboto and emulated modern CSS features including flex gaps, color mixing and dialog centering in a temporary copy. No changes to the app were needed. A current Chromium build and an Android WebView may differ in type layout, pixel rounding and strobe phase. Check on the intended device before publication.

## Optional modern-browser replay

Run from this directory with Linux, Bash, a C++17 compiler, Python 3 and Playwright with Chromium. The following script is an alternative for a current Chromium installation. Only the native and Qt capture routes ran in the preparation environment. This script uses the original app assets without Qt compatibility adaptations.

```sh
export SRC=/absolute/path/to/InstrumentTuner110_Android/app/src/main/cpp
bash tones.sh
python3 capture.py
```

Install the Playwright Chromium runtime or set CHROMIUM to the path of an existing local Chromium executable. The script writes en-US and ko-KR under the working directory. It leaves scratch outputs under tmp.

To replace these renders with device captures, choose each locale and the four settings above, keep the simulation toolbar closed, and capture the entire portrait screen with the app foregrounded. For the preset picker, select the four-string violin and reopen the picker. Check note labels and settings for clipping at the target font size.
