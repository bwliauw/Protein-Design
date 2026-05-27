# Protein Design Learning Path: PD-1 Minibinder with BindCraft

## Where Does Each Step Happen?

This project splits across two environments. Understanding this division is important before you start.

| Step | Where | Why |
|---|---|---|
| Prepare PDB target file | **Cursor (local)** | Python script, no GPU needed |
| Identify hotspot residues | **Cursor (local)** | Python + structure analysis |
| Run BindCraft (backbone, sequence, validation) | **Google Colab (online)** | Requires GPU |
| Analyze BindCraft output CSV | **Cursor (local)** | Python data analysis |
| Visualize PDB structures | **Browser (Mol\* Viewer)** | No install required |

**Cursor's role**: Pre-processing inputs for Colab, and post-processing/analyzing outputs from Colab. I (the AI) will write and help you run Python scripts here for both of those steps.

**Colab's role**: Running the actual machine learning models. You will paste parameters into a web form and click Run — no deep coding required on your part.

---

## Why BindCraft First

BindCraft ([GitHub](https://github.com/martinpacesa/BindCraft)) is the right starting point because:
- It runs the **full pipeline** in one tool: RFdiffusion (backbone) → ProteinMPNN (sequence) → AlphaFold2 (validation)
- It has a [Google Colab notebook](https://colab.research.google.com/github/martinpacesa/BindCraft/blob/main/notebooks/BindCraft.ipynb) — no local GPU needed
- Your collaborators already have hands-on success with it
- It outputs interpretable confidence metrics that teach you what "good" looks like

---

## Conceptual Map (What You're Learning)

```
Target Structure          Step 1: Backbone         Step 2: Sequence         Step 3: Validation
PD-1 (PDB: 4ZQK)  --->  RFdiffusion         --->  ProteinMPNN         --->  AlphaFold2
[Cursor: prep]           [Colab: GPU]              [Colab: GPU]              [Colab: GPU]
                                                                               |
                                                                         Passes filters?
                                                                   pLDDT > 80, iPTM > 0.55
                                                                               |
                                                              Yes: candidate  /  No: go back
                                                         [Cursor: analyze CSV output]
```

---

## Phase 1: Target Preparation (Done in Cursor)

**Goal**: Prepare a clean PDB file of PD-1 and identify which residues to target.

I will write a Python script here in Cursor that:
1. Downloads [PDB 4ZQK](https://www.rcsb.org/structure/4ZQK) — the PD-1:PD-L1 co-crystal structure
2. Extracts just the PD-1 chain (chain A) — BindCraft only wants the target, not the natural ligand
3. Identifies the interface residues (hotspots) by finding PD-1 residues that are close to PD-L1

Key PD-1 interface residues from literature (starting point): A132, I134, E136, F182, V209, L223

**What you'll end up with**: A clean `.pdb` file to upload to Colab, and a list of hotspot residue numbers.

---

## Phase 2: Running BindCraft (Done in Google Colab)

**Goal**: Generate and filter miniprotein binder candidates.

Steps:
1. Go to the [BindCraft Colab](https://colab.research.google.com/github/martinpacesa/BindCraft/blob/main/notebooks/BindCraft.ipynb)
2. Runtime → Change runtime type → T4 GPU (free tier)
3. Run the installation cells (just click Run, no coding)
4. Upload your PD-1 PDB file and fill in the parameter form

### Key Parameters to Understand

**Inputs**
- `target_pdb`: The clean PD-1 chain A file you prepared in Cursor
- `hotspot_res`: Residues you want the binder to contact (e.g. `A132,I134,E136`)
- `binder_length`: Start with `65-100` residues

**RFdiffusion settings** (backbone generation)
- `num_designs`: Number of backbone structures to try. Start with `10-20` to learn, scale to `100+` for real campaigns.
- `noise_scale`: Controls how "creative" the backbone is. Default is fine to start.

**ProteinMPNN settings** (sequence design)
- `num_seqs`: Sequences to design per backbone. Start with `8`.
- `sampling_temp`: Lower (0.1) = conservative sequences. Higher (0.5) = more sequence diversity.

**AlphaFold2 filter thresholds** (validation metrics — what to look for in output)
- `pLDDT`: Confidence that the binder itself folds correctly (0–100). Aim for > 80.
- `iPTM`: Confidence that the binder docks to the target (0–1). Aim for > 0.55.
- `PAE at interface`: Positional uncertainty at the binding interface. Lower is better (< 10 Å).

**First run**: 10 backbones × 8 sequences = 80 candidates. Expect ~5–15% to pass filters. This is normal.

---

## Phase 3: Analyzing Results (Done in Cursor)

**Goal**: Make sense of the output CSV and prioritize candidates.

I will write a Python script here in Cursor that:
1. Loads the BindCraft output CSV
2. Filters and ranks designs by pLDDT, iPTM, and PAE
3. Plots distributions so you can see where your designs cluster
4. Outputs a ranked shortlist

**Visualizing structures**: Open passing `.pdb` files in [Mol* Viewer](https://molstar.org/viewer/) (browser-based, no install). Check that the binder contacts your hotspot residues and that the interface looks physically reasonable.

---

## Phase 4: Iteration and Learning

Once you have a first run completed, these are the learning questions to ask:

1. **Did any designs pass?** If pLDDT is low → folding problem (try different binder length). If iPTM is low → binding problem (try different hotspot residues).
2. **Hotspot sensitivity**: Re-run with different hotspot residues. How does the binding mode change?
3. **Binder length**: Try shorter (50 aa) vs longer (120 aa). How does pass rate and interface area change?
4. **Secondary structure bias**: BindCraft allows biasing toward helical bundles (more thermostable). Compare to unconstrained.

---

## Suggested Learning Resources

- [BindCraft paper (Pacesa et al. 2024)](https://www.biorxiv.org/content/10.1101/2024.09.30.615802v1) — read the methods section; it explains the pipeline in plain terms
- [RFdiffusion paper (Watson et al. 2023, Nature)](https://www.nature.com/articles/s41586-023-06415-8) — Figure 1 is a great conceptual overview
- [ColabFold](https://colab.research.google.com/github/sokrypton/ColabFold/blob/main/AlphaFold2.ipynb) — run AlphaFold2 independently to build intuition for confidence metrics
- [Mol* Viewer](https://molstar.org/viewer/) — browser-based structure viewer, no install required

---

## Next Steps After PD-1 Minibinder

1. **RFdiffusion standalone** — understand what BindCraft is doing under the hood for backbone generation
2. **ProteinMPNN standalone** — learn sequence optimization in isolation
3. **Nanobody design** — BindCraft has a nanobody-specific mode; this is a natural bridge to your antibody engineering work
