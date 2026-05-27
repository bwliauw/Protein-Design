# Parameter Iteration Guide — PD-1 Minibinder

Use this guide after completing your first BindCraft run.
Each section describes one experiment: what to change, why, and what to look for.

---

## How to Use This Guide

1. Run `analyze_results.py` after each Colab run
2. Look at the failure diagnosis output and the plots
3. Pick the experiment below that targets your specific problem
4. Change only ONE parameter at a time so you can learn what it does

---

## Reading Your Results: Diagnostic Decision Tree

```
After running analyze_results.py:

Did any designs pass ALL filters?
├── YES → Look at top_candidates.csv. Note what binder length / interface region worked.
│         → Move to Experiment 4 (scale up) or Experiment 5 (diversity)
│
└── NO → What failed most?
         ├── Mostly pLDDT failures → Binder doesn't fold → Try Experiment 1 or 2
         ├── Mostly iPTM failures  → Binder doesn't bind → Try Experiment 3
         └── Mostly PAE failures   → Interface is uncertain → Try Experiment 5
```

---

## Experiment 1: Focused Hotspot Subset (Recommended Second Run)

**What**: Instead of all 22 interface residues, use only the tightly clustered C-terminal loop.

**Why**: Too many hotspot residues constrain RFdiffusion to design a binder that simultaneously contacts many scattered residues, which is geometrically hard. A focused patch gives the model more freedom.

**Parameter change**:
```
hotspot_res:  A113,A115,A117,A119,A120,A121,A122,A123,A124,A125,A126
```
(Remove the N-terminal strand and loop/beta region residues)

**What to watch**: Does iPTM improve? Does the binder consistently dock to the C-terminal loop region?

---

## Experiment 2: Shorter Binder Length

**What**: Reduce binder length to the 50–70 aa range.

**Why**: Shorter binders are thermodynamically harder to design (less hydrophobic core) but have several advantages:
- Easier to synthesize
- Better tissue penetration
- Less likely to be immunogenic
- Force the model to be efficient with interface contacts

**Parameter change**:
```
binder_length: 50-70
```

**What to watch**: Does pass rate drop? Does pLDDT decrease (harder to fold small proteins)? If you get any passing designs, check interface area in the CSV — they should bury ~600+ Å².

---

## Experiment 3: Longer Binder Length

**What**: Increase binder length to 100–130 aa.

**Why**: More residues = more surface to pack a hydrophobic core = easier to fold. Also provides more "material" to wrap around the PD-1 surface and make more contacts. This typically increases pass rate.

**Parameter change**:
```
binder_length: 100-130
```

**What to watch**: Does pLDDT improve? Does interface area in the CSV increase? Compare to your shorter binder run.

---

## Experiment 4: Scale Up Number of Designs

**What**: Increase to 50 backbones once you've found working parameters.

**Why**: 10 designs is a learning run. Real campaigns use 100–500+ backbones. With good parameters, you want to generate a library of diverse passing candidates.

**Parameter change**:
```
num_designs: 50
num_seqs:    8
```

Note: This run will take ~2–4 hours on a free T4. Consider Colab Pro ($10/month) for longer sessions.

**What to watch**: Does the diversity of passing designs increase? Are there clusters of similar-looking binders (same backbone topology) or many different solutions?

---

## Experiment 5: Increase ProteinMPNN Sequence Diversity

**What**: Increase `sampling_temp` to allow ProteinMPNN to explore more of sequence space.

**Why**: At low temperature (0.1), ProteinMPNN picks the single most likely amino acid at each position. At higher temperature (0.3–0.5), it samples more diverse sequences for the same backbone. This helps when pLDDT is borderline — you may find a better-folding sequence variant.

**Parameter change**:
```
sampling_temp: 0.3   (or 0.5 for even more diversity)
num_seqs:      16    (increase sequences per backbone to compensate for lower hit rate)
```

**What to watch**: Does the range of pLDDT values broaden? Do you find any high-pLDDT outliers?

---

## Experiment 6: N-Terminal Hotspot Only (Alternative Binding Mode)

**What**: Target the opposite face of the PD-1 interface.

**Why**: PD-L1 makes contacts across two distinct regions of PD-1. You might be able to design binders that use a completely different docking mode — useful for understanding binding geometry and potentially finding binders that don't compete with each other.

**Parameter change**:
```
hotspot_res: A18,A19,A20,A23,A26,A54,A56,A58,A63,A66,A76
```
(N-terminal strand + loop/beta region only, no C-terminal loop)

**What to watch**: Does the binder contact a different surface? Are the resulting structures obviously different in shape from Experiment 1?

---

## Tracking Your Experiments

| Run | hotspot_res | binder_length | num_designs | Pass rate | Notes |
|-----|-------------|---------------|-------------|-----------|-------|
| 1   | All 22 residues | 65-100 | 10 | ?% | Baseline |
| 2   | C-term loop only | 65-100 | 10 | ?% | Focused hotspot |
| 3   | All 22 residues | 50-70 | 10 | ?% | Shorter binder |
| 4   | All 22 residues | 100-130 | 10 | ?% | Longer binder |
| 5   | Best hotspot set | 65-100 | 50 | ?% | Scale up |

Fill in the pass rates and notes as you run each experiment. This table is your learning record.

---

## Viewing Structures in Mol* Viewer

For each top candidate PDB:
1. Go to https://molstar.org/viewer/
2. Drag and drop the `.pdb` file onto the viewer
3. Also drag and drop `pd1_chain_A.pdb` to load both

Things to look for:
- Is the binder (usually shown in a different color) sitting on the expected hotspot surface?
- Is the interface well-packed (no large gaps)?
- Does the binder look like a defined secondary structure (helix bundle, beta sheet) or an unstructured loop?

Use the **Sequence** panel on the right to highlight specific residues and confirm hotspot contacts.
