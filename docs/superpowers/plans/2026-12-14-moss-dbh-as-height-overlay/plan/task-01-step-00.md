#### Step 0: give Sam the points to raise

- [ ] **Step 0 (orchestrator): give Sam bullet points, not prose, for a message to Druel et al.** Cover:
  - b₁ = 0.41 kPa⁻¹ against the paper's text, which says a₁ and b₁ were chosen so that conductance is almost independent of VPD, while 0.41 is three times the grass value of 0.14 and gives a steeper response ("Parameters from Druel et al. beyond the allometry" in the spec). The question is what they meant, and which values their runs used.
  - `x = a₁ − b₁ × VPD` reaches 0 at a VPD of 2.07 kPa and `fvpd` is negative above it; ORCHIDEE's `diffuco.f90` has no guard. Did their runs ever reach that VPD?
  - Which `k_l_max` their runs used: Table 2 prints 0.05 d⁻¹, while the supplement's search range (0.005–0.025) and posterior (0.0050) and the code default (`npp0_c(4)`) all give 0.005 (spec, "Decline: Eq. 3 and Eq. 4"). The spec asks to revisit the 0.005 if their runs used 0.05.

  Wording, recipients, and channel are Sam's.
