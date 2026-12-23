# Dev6 failure analysis

[Validation](../README.md) · [Failure ledger](ledger.csv) · [Counterfactual replay](bound-comparison.csv) · [Input hashes](../../../tests/v0.1.1-dev7/prestudy/INPUTS.sha256)

The ledger follows the 102 dev6 departures on the original time axis. Of those, 52 crossed only the strict sub-cent threshold, 45 also had three consecutive errors above one cent and five exceeded five cents for three readings. In 51 trials the last three readings failed to agree with the target. The other 51 recovered by the end. Several settings can describe one recording.

The original output correction did not change the measured frequency anywhere in the evaluation interval on 89 of these paths. It was inactive at all three readings of the first departure on 99 paths. Extending an existing correction alone has little opportunity to help these cases. The independent guide check found 24 paths with local agreement at the largest error, shrinking to 14 when the comparison also had to survive a one-hop time shift. This is an exploratory subset.

The numerical limit after a suspected re-pluck was active on 32 paths. Removing that limit in a host-only experiment increased strict arrivals from 856 to 869, but raised departures from 102 to 137, increased departures exceeding five cents from five to 13 and cut terminal agreement from 742 to 710. The unbounded variant was discarded. The app retains the original clamp.

The [observer](../baseline/observer.csv.gz) includes 6,989 observations across 167 trajectories with and without departure. Its instrumented build must reproduce the public stream hashes before internal observations are accepted. The files here document diagnosis on dev5 and dev6. The final dev7 comparison lives in the [response report](../response/README.md).
