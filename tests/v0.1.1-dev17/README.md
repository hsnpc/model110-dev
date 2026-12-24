# Replaying 0.1.1-dev17

[Results and scope](../../validation/v0.1.1-dev17/README.md) · [Implementation](../../docs/v0.1.1-dev17/DEVELOPMENT.md) · [Original proposals](../../docs/v0.1.1-dev17/PLAN.md)

## Inspect a delivered copy

Run the following commands from the developer kit root. The top-level verifier needs only Python 3.11 or later. The regression and optional viewer checks have their own dependencies.

~~~bash
python3 -B tests/v0.1.1-dev17/verify.py
python3 -B tests/v0.1.1-dev16/verify.py
python3 -B tests/v0.1.1-dev17/regression/verify.py "$PWD" "$PWD/validation/v0.1.1-dev17/regression"
node tests/v0.1.1-dev17/check_view.cjs validation/v0.1.1-dev17/index.html
python3 -B tests/v0.1.1-dev17/verify_view.py validation/v0.1.1-dev17/index.html
~~~

The Node check exercises all cases in a simulated DOM at three plot widths. The optional last check uses Python Playwright with its installed Chromium. Set CHROMIUM to a working executable path if needed. The viewer itself opens as an ordinary local HTML file. Its case selector covers the 1,446 development movements changed between dev15 and dev16. The complete crossed set is summarized separately. No audio is embedded.

## Rebuild the paired evidence

Use a fresh Linux scratch directory on a local file system. Keep a pristine kit for comparison. The replay scripts write to a disposable **copy** of its validation tree. They never update its original checksum list. Use one scratch directory per candidate to prevent reuse of incompatible cached rows. Run with assertions enabled, the same compiler and binary64 environment for digest comparisons, and exact archived inputs. A different toolchain can change traces. Record any differences before reusing evidence.

Dependencies include Bash, GNU patch, GCC 14.2, Python 3.11+, NumPy, SciPy, Pandas, SoundFile, libsndfile, GNU coreutils and the historical utilities in this kit. The prefix replay uses single-threaded Linux fork and waitpid. The longer regression and confirmation procedures have separate input and disk requirements. Leave enough storage for the audio, host builds and multiple caches. Run the timing stage last on an idle host.

Set absolute environment variables APP13, APP15, APP16 and APP17 to the four Android project roots that directly contain app/. Set AUDIO to the expanded real-audio directory that contains catalog.csv and SCRATCH to the clean working directory. Use the dev16 kit as the historical source if applying just the changed files. The published dev14 comparison is retained in the dev16 tables. See the [dev16 replay](../v0.1.1-dev16/README.md) to rebuild earlier guides and outputs. The study directory contains the exact subset of frozen pre-implementation tables needed here.

~~~bash
export DEV="$PWD"
export JOBS=3
runner="$DEV/tests/v0.1.1-dev17/replay.sh"
bash "$runner" sources variants build
bash "$runner" controls observe arms primary
bash "$runner" reports matrix
bash "$runner" additional margins sanitize
bash "$runner" host timing
bash "$runner" viewer
~~~

- **sources and variants** check both inventories, the studied selection and a constructed floating-point edge. Patch fragments reconstruct the experimental source files in scratch. The initial combined app used the typed RootRun. The A8 test arm uses the earlier equivalent sparse representation on the component inputs. A9 is always loaded from APP17 for product measurements.
- **build and controls** compile independent native archives and the unchanged 30-field driver. Every dev15 no-turn and matched-dip control is rendered. The command also prepares all dev13 guides. In the measured incremental run only the two dev13 guide sets needed to rescore affected nine-start rows were rendered.
- **observe and arms** use an instrumented dev16 build and three additional calculations on each unmodified tracking path. Isolated branch computations hold independent display state within a fresh process per input. They share the incoming pitch and do not alter the detector. All dev16 outputs must match the archived stream hashes. See [precision](precision/README.md) for the experimental rounding detail. To repeat the early diagnostic sweeps, run screen/btrial.py and screen/last.py after observe, with X set to the study directory and SCRATCH set to the same working directory.
- **primary** directly checks the product on every movement from the 43,344-row union and all 5,184 untreated controls. live17.py handles the 6,223 selected movements and all controls. It verifies the four-arm comparison on all 1,485 previously changed inputs including the 39 controls. unchanged.py independently tests the other 37,121 movement inputs on the product and requires full output equality to the archive. Each branch of the prefix runner inherits only bytes already consumed by the single-threaded tuner, at completed callback blocks. Different sample rates, settings and recording sources are separate executions.
- **reports** uses one archived row for each repeated condition. It scores every changed stream anew, verifies the old scorer on the same timestamps, and accounts for changed controls separately. The dev15 guide is primary outside the historical and inherited panels. The scored guide is never given to the app. Reused score rows require equal full output hashes and the same fixed guide.
- **matrix** renders the other 112,176 signed movements on dev16. The counter in fast17.py records actual successful publications in reconcileRoot, including any whose exposed frequency rounds back to the original. The first pass on some selected inputs used the equivalent single-process counter in screen17.py. For each nonzero count, matrix17.py runs the standalone dev17 driver and verifies an instrumented replay with the original branch. It also recaptures a deterministic input per available source, path and setting. A zero publication count rules out a dev17 edit under these two exact builds. The first eligible operation must pass the same initial checks in both, including the original pitch margins. Every wider case requires an earlier accepted operation. No tracking state reads the result. This rule must be reconsidered if either app changes.
- **additional, margins and sanitize** check shifts and gain, bass, swelling companions, prescribed boundary oscillation, sanitizer builds, chunking, reset and non-microphone routes. The historical margin17.csv scratch name refers to the rejected A8 control. marginFinal.csv always denotes the standalone A9 product. The saved CSV files carry unambiguous build names.
- **host, timing and viewer** run the inherited suites, deterministic debug trace comparison, alternating timing samples and an offline viewer check. A disabled private fixture is distinct from a successful check. Test helpers are isolated from the packaged Android app.

## Separate studies

Use the independent [phase 3](phase3/README.md), [confirmation](confirmation/README.md) and [regression](regression/README.md) directions for those panels. For phase 3 use X set to this directory's study subdirectory. For confirmation, CANDIDATE_HOME must point to SCRATCH/final17 if sharing the primary run's A9 archive. Respect the frozen input manifest and candidate checksum. The detailed comparison distinguishes preprocessing exposure and excluded files.

The [Android audit](../../validation/v0.1.1-dev17/build/android/README.md) lists the SDK, packaging checks, ABI filters and build logs. Android tool downloads, signing files, local video files, decoded PCM and working binaries are excluded. Run the wrapper in a clean copy with the SDK location configured for your machine. Debug signatures and ZIP timestamps can differ between local builds.

The [direct follow-up](supplement/README.md) replaces the retained-row interpretation for 864 unisons and all 93 private traces. Its standalone audit command accepts --complete. The archived benchmark was run three times without other replay jobs. For the run2 and run3 subdirectories repeat the timing command with those output directories. The pooled table takes the median over the 18 underlying observations per scenario per build. Host CPU costs vary between runs.
