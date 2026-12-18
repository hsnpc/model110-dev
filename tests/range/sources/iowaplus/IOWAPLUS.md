# University of Iowa MIS · additional scale excerpts

Lawrence Fritts, University of Iowa Electronic Music Studios, [Musical Instrument Samples](https://theremin.music.uiowa.edu/mis.html). The site permits use in any project without restrictions. The publisher provides instrument details, performers and production credits on the linked instrument pages. The CSV records each original URL and SHA-256 digest. Examples include [guitar](https://theremin.music.uiowa.edu/MISguitar.html), [B-flat trumpet](https://theremin.music.uiowa.edu/MISBbtrumpet.html) and [bells](https://theremin.music.uiowa.edu/MISbells.html).

## What is included

This additional subset contains 739 individual strikes, plucks, bowed or blown notes from 69 source files, with 273 pp, 273 mf and 193 ff events. It spans C2 through B7 across the collection. There are 22 instrument labels when arco and pizzicato from the same instrument are combined. Instrument variants such as alto flute and bass flute have separate labels. The original scale files can share a player, session, room and instrument. Events from a single scale are correlated observations.

| Family | Events | Instruments or techniques |
|---|---:|---|
| Woodwinds | 288 | Flute with vibrato, alto flute, bass flute, B-flat and E-flat clarinets, bass clarinet, bassoon, alto saxophone with vibrato, soprano saxophone without vibrato |
| Brass | 131 | B-flat trumpet without vibrato, bass trombone, tenor trombone, tuba |
| Bowed strings | 76 | Violin, viola, cello, double bass |
| Plucked strings | 100 | Raimundo 118 guitar and pizzicato violin, viola, cello and double bass |
| Pitched percussion | 144 | Marimba with yarn mallets, xylophone with rosewood mallets, sustained vibraphone, bells with plastic mallets |

The recordings have unequal coverage by instrument, technique, pitch and dynamic. The dynamics are the provider's performance markings. They do not express calibrated volume. Guitar and marimba files in this selection are 96 kHz stereo. The others are 44.1 kHz mono or stereo. Channel 0 is used throughout.

## How the time ranges were chosen

IDs beginning with `iop_` identify individual notes in ascending chromatic recordings. Consecutive ranges within one file never overlap. The file name provides the scale endpoints and expected number of notes. An independent detector located the events in the first channel. It used a downsampled, high-pass copy for timing, grouped active 10 ms blocks and searched thresholds from 12 to 40 dB below peak power for a regular sequence with at least 750 ms between starts. Each range begins up to 200 ms before the detected event and ends at most 2.3 seconds after it, shortened for the next event or end of file. The common preparation stage reads the original samples within these ranges and estimates onset independently.

An FFT on up to 550 ms from each event checked the strongest spectral peak and nearby harmonic energy against the nominal note in scale order. The audit kept events with an absolute dominant-peak offset below 50 cents from a harmonic of the expected note and at least 65% of the selected peak energy within 65 cents of that series. These are label and segmentation checks performed without tuner output. The harmonic test alone cannot disambiguate all octave errors. The screen can favor harmonic instruments and underrepresent short or unusually tuned notes. Deliberately shifted test signals should be generated after this audit.

## Recreate the source directory

Use Python 3.12. Supply the original per-note source manifest or the expanded source CSV with the same paths. The fetcher selects `iop_` records only. Allow about 900 MB for the original AIFF files before any excerpt generation. From the directory holding the script and reference manifest, run the following commands, substituting the chosen reference filename if necessary.

~~~sh
python3 iowaplus.py manifest.csv recordings/iowaplus
python3 iowaplus.py manifest.csv recordings/iowaplus --offline
~~~

The resulting `recordings/iowaplus/manifest.csv` carries the frozen nonoverlapping start and end times in seconds. Feed this CSV to the shared preparation script. There is no need to estimate the scale boundaries again. The optional audit CSV includes the segmentation threshold, harmonic peak-energy fraction, strongest peak's cents offset from its closest harmonic of the expected note, and dominant peak frequency. It does not measure sub-cent tuning error.
