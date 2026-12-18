#### Step 2: implement

- [x] **Step 2 (implementer).** The edits as this task's Files say, each commented with the rule and its source: the non-vascular branch in `CalculatePostFireMortality`, and the survivor leaf-burn-fraction function returning 0 for a non-vascular PFT instead of the live-moss entry. Before editing the `FatesNvp` testmod (the CTSM file in Files), invoke `ctsm-system-tests`. Unit suites, build, commit FATES. The test-writing agent, re-dispatched, then runs Step 1's mutations against that commit; then review, and commit CTSM.
