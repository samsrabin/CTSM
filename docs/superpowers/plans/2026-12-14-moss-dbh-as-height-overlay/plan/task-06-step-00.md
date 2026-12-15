#### Step 0: check the sites

- [ ] **Step 0 (orchestrator).** Re-check the `d_cum` sites against the `canopy_layer_yesterday` template (declaration `:89`, `NanValues` `:366`, `Copy` `:704`, `Dump` `:1094`, fusion `:956-957`, restart `:124`, `:826-828`, `:2321`, `:2731`, `:3393`, `:3747`), noting that `d_cum` also goes in `ZeroValues` so that recruits, cold start, and inventory start begin at 0. Confirm that `PRTMaintTurnover` has one caller (`EDMainMod.F90:569`) and that `base_turnover(leaf_organ)` is a daily fraction.
