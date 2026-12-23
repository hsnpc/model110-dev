# Instrument Tuner 110 · 0.1.1-dev16 development kit

[Validation results](validation/v0.1.1-dev16/README.md) · [Offline replay viewer](validation/v0.1.1-dev16/index.html) · [Engineering notes](docs/v0.1.1-dev16/DEVELOPMENT.md) · [Replay guide](tests/v0.1.1-dev16/README.md) · [Archive](docs/README.md)

This development candidate improves relative settling on specific plucked and struck recordings. The fresh confirmation group showed no reduction in departures. The comparison includes adverse results, alternate references and the implementation limits. Review the validation notes before promoting this build.

Extract the kit first and open the HTML viewer locally. It contains all 2,880 historical movements for dev14, dev15 and dev16. No audio is needed to inspect results. Signal replay needs the separate development app sources and test recordings.

Keep the kit separate from the Android source tree. The [app patch](docs/v0.1.1-dev16/model110-dev16.patch) applies to the dev15 develop commit edb2977. The Android source ZIP contains the complete app. Private recordings, signing keys and Android tool downloads are excluded.
