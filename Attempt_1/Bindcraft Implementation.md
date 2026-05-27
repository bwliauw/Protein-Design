# Bindcraft Implementation

## Notes

### BindCraft parameters by optimization stage (from Nature Methods, Sec. "BindCraft design protocol")

Source: [https://www.nature.com/articles/s41586-025-09429-6#Sec9](https://www.nature.com/articles/s41586-025-09429-6#Sec9)

#### 1) Hallucination stage (AF2 multimer backprop design loss)

These are the objective terms optimized during hallucination, with default weights from the paper:

- `binder confidence pLDDT` (weight `0.1`): increases predicted structural confidence of the binder.
- `interface confidence i_pTM` (weight `0.05`): increases confidence of binder-target interface quality.
- `binder pAE` (weight `0.4`): lowers normalized predicted alignment error within the binder.
- `binder-target pAE` (weight `0.1`): lowers normalized predicted alignment error across binder-target chains.
- `intra-binder contact loss` (weight `1.0`): promotes compact internal residue contacts in the binder.
- `target-binder contact loss` (weight `1.0`): promotes interface contacts; if hotspots are specified, non-hotspot target regions are masked from this term.
- `radius of gyration` (weight `0.3`): encourages compact binder geometry.
- `helicity loss` (weight `-0.3`): biases secondary-structure tendency (promote/suppress helical character).
- `N&C termini loss` (optional, weight `0.1`): brings binder N and C termini closer for loop-splicing applications.

Hallucination trajectory rejection gates used in this stage:

- Reject if `pLDDT < 0.7`.
- Reject if fewer than `7` interface contacts.
- Reject if significant backbone clashes are present.

#### 2) ProteinMPNN stage (MPNNsol sequence optimization)

In this stage, the pipeline optimizes sequence stability/solubility while preserving the interface:

- `interface-preserved zone`: residues within `4 A` of the target are kept fixed.
- `num redesigned sequences`: `20` sequences are generated for non-interface core/surface residues.
- `sampling temperature`: `0.1` (controls sequence diversity vs conservativeness).
- `backbone noise`: `0.0` (no added backbone perturbation during sequence design).

#### 3) AlphaFold2 stage (AF2 monomer reprediction and filtering)

After MPNNsol redesign, sequences are repredicted with AF2 monomer and filtered using these AF2 metrics:

- `pLDDT > 0.8`: high predicted confidence for the complex.
- `i_pTM > 0.5`: minimum interface confidence threshold.
- `i_pAE < 0.35`: maximum allowed interface alignment error.

AF2 reprediction settings used in this step:

- `3 recycles`.
- `2 template-based AF2 monomer models`.
- `single-sequence mode`.

Related post-AF2 structural quality filters (same pipeline stage):

- `binder RMSD (bound vs unbound) < 3.5 A`.
- Additional Rosetta/interface chemistry filters are applied downstream for final candidate selection.

### Plain-English glossary (what these mean in practice)

- `pLDDT`: "How sure is the model about local structure?" Higher means the predicted fold looks trustworthy residue-by-residue.
- `i_pTM`: "How sure is the model that binder and target are docked correctly?" Higher means more confidence in the interface placement.
- `i_pAE`: "How uncertain is the model about relative positions across the interface?" Lower is better; lower means tighter confidence on binder-target geometry.
- `pAE` (general): Predicted distance-position error between residue pairs; lower means less uncertainty in relative placement.
- `interface contacts`: Count of close residue-residue touches between binder and target; more contacts usually means a more engaged interface.
- `backbone clashes`: Unrealistic atomic overlaps in the protein backbone; clashes usually indicate physically implausible structures.
- `radius of gyration`: A compactness score; lower values usually mean a tighter, less floppy binder shape.
- `helicity loss`: A bias term that nudges designs toward or away from helix-like secondary structure.
- `N&C termini loss`: A bias to keep binder ends closer together, useful when inserting/splicing binders into loops or constrained contexts.
- `sampling temperature` (ProteinMPNN): Creativity knob for sequence generation. Lower = safer/more conservative sequences; higher = more diverse/risky sequences.
- `backbone noise`: Artificial perturbation added during sequence design; higher can improve robustness but may reduce fit to the exact backbone.
- `recycles` (AF2): Number of refinement passes AF2 takes internally; more recycles can improve predictions but increases compute time.
- `single-sequence mode`: AF2 predicts without multiple-sequence-alignment support; stricter and useful for reducing false confidence from evolutionary signal.
- `RMSD (bound vs unbound)`: How much the binder shape changes between complexed and alone states; lower suggests the binder is pre-organized and likely more stable.

### Main parameters users usually modify during minibinder generation

- `target_pdb` / `starting_pdb`: target structure file to design against.
- `chains`: which chain(s) on the target are considered during design.
- `target_hotspot_residues` / `hotspot_res`: where on the target to focus binder placement.
- `lengths` / `binder_length`: min and max binder length, which strongly affects fold/interface solutions.
- `number_of_final_designs` (or trajectory count like `num_designs`): how many accepted designs to collect.
- `num_seqs`: number of ProteinMPNN sequences sampled per accepted backbone.
- `sampling_temp`: sequence diversity knob for ProteinMPNN sampling.
- Filter strictness (`Default` vs `Relaxed`) or explicit thresholds (`pLDDT`, `i_pTM`, `i_pAE`): controls pass rate vs quality stringency.
- Optional advanced protocol selectors (`design_protocol`, `prediction_protocol`, `interface_protocol`): changed when defaults underperform on a target.

Recommended tuning order:

1. Set `hotspot_res` and `binder_length` first.
2. Increase trajectory/design count (`num_designs` or `number_of_final_designs`) for sampling depth.
3. Adjust `num_seqs` and `sampling_temp` for sequence diversity.
4. Relax or tighten filters based on pass rate and downstream experimental goals.

## Plan

- Initial tests to get a hang of implementing Bindcraft and using colab to generate structures is done using PD1

## Tasks

- 

## Open Questions

- 