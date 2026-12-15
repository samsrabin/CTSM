#### Step 9: tune the four moss fuel-moisture coefficients

- [ ] **Step 9 (formerly 4): tune the four moss fuel-moisture coefficients (carried forward from
  Task 9, 2026-09-01).** All four have been placeholders since Task 1 Step 0 and none has a
  source. They now sit at intercept 0, slope 0.7 for **both** classes, chosen for simplicity
  after the original live intercept of 0.3 turned out to exceed the moss moisture of
  extinction and make live moss structurally unburnable. Two things to settle:
  (a) **the extinction threshold.** With this map moss stops carrying fire at
  fwet ~ 0.354, since extinction sits at `MEF/slope` = 0.2475/0.7. Set the slope from the extinction
  wetness Step 7 found, with the MEF that follows from Step 6's SAV; there is no evidence
  behind 0.7.
  (b) **whether live and dead moss should differ at all.** They are currently identical, so
  the two namelist pairs are redundant at default. If dead moss should be the drier of the
  two — the conventional ordering for dead versus live fuel — that argues for a lower dead
  slope. If the living mat is the sun- and wind-exposed surface while dead fines sit beneath
  it, the reverse may hold for moss specifically. Decide and record the reasoning.
  The perturbed-coefficient comparison Task 13 Step 3 describes is the instrument for (b) and the check on (a).

  **Ordering is load-bearing: this runs after Steps 4–8 (Sam, 2026-10-28)**, for the reason Step 8 gives. Step 7 supplies the wetness (a) solves for. Step 6 settles SAV, which sets the MEF in (a)'s `MEF/slope`, and the fuel-bed density, which sets the packing ratio and so the rate of spread the perturbed-coefficient comparison measures. Steps 4 and 8 set how much moss there is to burn, and Step 8 may change the wetness proxy these coefficients map from. Step 4's overlay plan also changes what a burn does to moss: fire kills moss plants in proportion to the live moss it consumes, rather than defoliating every plant. Tune first and the coefficients are fitted to a fuel bed those steps then change.
