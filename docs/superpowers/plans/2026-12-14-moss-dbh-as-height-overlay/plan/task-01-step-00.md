#### Step 0: give Sam the points to raise

- [x] **Step 0 (orchestrator): give Sam bullet points, not prose, for a message to Druel et al.** Cover:
  - b₁ = 0.41 kPa⁻¹ against the paper's text, "We thus defined the coefficients a1 and b1 (see Table 2) so that the VPD dependence of leaf stomatal conductance fvpd in Eq. (2) is almost independent of VPD", while 0.41 is three times the grass value of 0.14 and gives a steeper response (spec §5.6). The supplement's search range for b₁, 0.15 to 0.45 (`docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md`, decision 6a), lies wholly above the grass 0.14, so the fit could not have produced a flatter `fvpd` than grass's. The question is what they meant, and which values their runs used.
  - `x = a₁ − b₁ × VPD` reaches 0 at a VPD of 2.07 kPa and `fvpd` is negative above it; ORCHIDEE's `diffuco.f90` has no guard. Did their runs ever reach that VPD?
  - Which `k_l_max` their runs used: Table 2 prints 0.05 d⁻¹, while the supplement's search range (0.005–0.025) and posterior (0.0050) and the code default (`npp0_c(4)`) all give 0.005 (spec §5.3). The spec asked to revisit the 0.005 if their runs used 0.05.

  Wording, recipients, and channel are Sam's.
