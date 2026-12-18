#### Step 5: system tests

- [x] **Step 5 (Sam): system tests.** Expected: no test changes answers. Any FATES moss test starting past `FatesCheckParams` shows the moss file passes the new checks.
  - **Done (Sam, 2026-12-18):** the closed-mat test and the nocomp cold-start moss test (`SMS_Ly2_D_Mmpi-serial.1x1_ALP2.I2000Clm60Fates.derecho_intel`, testmods `clm-FatesColdNoCompFixedBioGeo--clm-FatesNvp--clm-FatesALP2MossClosedMat` and `…--clm-FatesALP2BareGrassMoss`), built at CTSM `ef72cde9d` (FATES `159b3eeb4`), in `tests_1218-095754de`, pass every step, NLCOMP and BASELINE against Task 5's run included: no answer changes. Both runs got past `FatesCheckParams`, so the source tree's moss file and the closed-mat test's file pass the new checks.
