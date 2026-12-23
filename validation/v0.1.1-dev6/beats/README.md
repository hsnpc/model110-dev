# Beat suppression

[Main report](../README.md) · [Three-way hashes](three-way.csv) · [Adjacent readings](../safety/beats/adjacent.csv) · [Measured minima](../safety/beats/minima.csv) · [New trajectories](expanded-summary.csv)

## Historical panel

For the original 2,640 test streams, every dev6 stream matches the archived dev4 digest. The 20 dev5 differences were isolated by disabling the 2f and 3f support check. These differences occurred in the published pitch. The tracking state, targets and independent strobe data matched across the two current replays. The panel has 207,120 callbacks, including startup and silence. A pitch step needs two consecutive valid measurements.

| Window | Compared pairs | Steps above 1 cent, dev5 | Dev6 | Steps above 5 cents, both |
| --- | ---: | ---: | ---: | ---: |
| All paths | 160,072 | 29,804 | 29,798 | 9,093 |
| 792 stationary trials | 48,015 | 4,902 | 4,899 | 1,056 |
| Within 48 ms of measured minima | 11,074 | 837 | 835 | 162 |

The complete panel includes actual changes of pitch. A step count can reflect the response to that motion. On all paths combined, two steps newly exceeded one cent and eight fell below the threshold. None newly exceeded it in the stationary subset or in the 48 ms measurement. The latter uses a subset of 660 runs with identifiable minima. The 24 ms and 72 ms windows in the same table show sensitivity to the choice of time span. These windows overlap.

## Additional tests

The new panel uses 48 deterministic settings, eight shapes and three modes. It varies the separation between tones, their relative level, decay, starting phase, tuning direction, input sample rate and reference pitch. It includes a stationary mixture, one moving component, a shared turn, changing partials, vibrato and a single line. The full measurement starts 100 ms after onset. The trough window follows the generated envelope. The after window is 100–600 ms after the imposed stop. Only signals long enough for late checks contribute late samples. A row with zero scheduled positions adds no evidence of a successful hold.

The expanded set is reported separately from the original and from the two historical 540-trial stress panels. See the [generated controls](../curves/README.md) for the distinct case in which the second and third partials traded strength.

| New panel | Trials | Dev5 | Dev6 |
| --- | ---: | ---: | ---: |
| Full playback, steps above 1 cent | 1,152 | 21,434 | 21,423 |
| Full playback, steps above 5 cents | 1,152 | 10,446 | 10,446 |
| Troughs, steps above 1 cent | 432 | 2,115 | 2,115 |
| Troughs, steps above 5 cents | 432 | 567 | 567 |
| After the turn, holds within 1 cent | 1,152 | 741 | 744 |

Eleven of 1,152 streams have a changed pitch. The component error and step counts are distinct. The generated pitch can legitimately move during a beat. For paired details see [expanded-diffs.csv](expanded-diffs.csv). The late comparison retains the same totals.
