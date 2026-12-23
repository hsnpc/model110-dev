# Rejected candidate

These files describe the earlier 8e210e02 build only. The dev10 column here means the rejected candidate. It reached the same 84 historical departures as the shipped source but changed additional trajectories. Its second-turn test delayed two shared midpoint crossings against the frozen dev9 control. The same crossings are unchanged in the final candidate. Further screening data sit in the bank, safety and transfer reports. Partial screening of the initial candidate is separate from the complete final comparison.

To reproduce this variant, copy the delivered project into a temporary directory and apply [initial.patch](../../../tests/v0.1.1-dev10/experiments/initial.patch) with patch -p1 at the copy's root. Rebuild with the same native driver. Verify the reconstructed library against [native.sha256](native.sha256). Do not use the release inventory for this temporary variant.
