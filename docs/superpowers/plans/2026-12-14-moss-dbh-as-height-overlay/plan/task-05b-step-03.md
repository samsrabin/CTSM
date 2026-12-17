#### Step 3: mutation for the mirror

- [ ] **Step 3 (test-writing agent, re-dispatched).** Invoke `writing-tests-before-the-implementer` and `pfunit-tests` first. Against Step 2's commit, commit a mutation that applies the new conditions to every PFT, show the mirror that covers them red, and `git revert` it. Do not edit a test file. Step 2's reviews then run, with this evidence in front of them, and once they converge, commit CTSM.
