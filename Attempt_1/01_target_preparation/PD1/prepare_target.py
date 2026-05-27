"""
prepare_target.py
-----------------
Downloads PDB 4ZQK (PD-1 bound to PD-L1), extracts the PD-1 chain,
and identifies hotspot residues at the PD-1:PD-L1 interface.

Outputs:
  - pd1_chain_A.pdb   : clean PD-1 structure for BindCraft
  - hotspot_residues.txt : residues to specify as hotspots in BindCraft

Run:
  python3 prepare_target.py
"""

import urllib.request
import os
from Bio import PDB
from Bio.PDB import PDBParser, PDBIO, Select

# ─── Configuration ─────────────────────────────────────────────────────────────

PDB_ID = "4ZQK"
PD1_CHAIN = "A"       # PD-1 is chain A in 4ZQK
PDL1_CHAIN = "B"      # PD-L1 is chain B in 4ZQK
CONTACT_CUTOFF_A = 5.0  # Angstroms — residues within this distance are "hotspots"
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

# ─── Step 1: Download PDB ──────────────────────────────────────────────────────

raw_pdb_path = os.path.join(OUTPUT_DIR, f"{PDB_ID}.pdb")

if not os.path.exists(raw_pdb_path):
    print(f"Downloading {PDB_ID} from RCSB PDB...")
    url = f"https://files.rcsb.org/download/{PDB_ID}.pdb"
    urllib.request.urlretrieve(url, raw_pdb_path)
    print(f"  Saved to: {raw_pdb_path}")
else:
    print(f"  {PDB_ID}.pdb already exists, skipping download.")

# ─── Step 2: Parse structure ───────────────────────────────────────────────────

parser = PDBParser(QUIET=True)
structure = parser.get_structure(PDB_ID, raw_pdb_path)

# Use the first model (X-ray structures typically have one model)
model = structure[0]

print(f"\nChains in {PDB_ID}:")
for chain in model:
    residues = [r for r in chain if r.id[0] == " "]  # only standard residues
    print(f"  Chain {chain.id}: {len(residues)} residues")

# ─── Step 3: Identify interface (hotspot) residues ────────────────────────────

print(f"\nFinding PD-1 residues within {CONTACT_CUTOFF_A} Å of PD-L1...")

pd1_chain = model[PD1_CHAIN]
pdl1_chain = model[PDL1_CHAIN]

# Collect all atoms from PD-L1
pdl1_atoms = list(pdl1_chain.get_atoms())

hotspot_residues = []

for pd1_res in pd1_chain:
    # Skip non-standard residues (water, ligands, etc.)
    if pd1_res.id[0] != " ":
        continue

    in_contact = False
    for pd1_atom in pd1_res.get_atoms():
        for pdl1_atom in pdl1_atoms:
            dist = pd1_atom - pdl1_atom
            if dist < CONTACT_CUTOFF_A:
                in_contact = True
                break
        if in_contact:
            break

    if in_contact:
        res_name = pd1_res.resname
        res_num = pd1_res.id[1]
        hotspot_residues.append((PD1_CHAIN, res_num, res_name))

print(f"\n  Found {len(hotspot_residues)} hotspot residues on PD-1:")
print(f"  {'Chain':<6} {'ResNum':<8} {'ResName'}")
print(f"  {'-'*25}")
for chain, num, name in hotspot_residues:
    print(f"  {chain:<6} {num:<8} {name}")

# Format for BindCraft input (e.g. "A62,A63,A74")
bindcraft_hotspots = ",".join(f"{chain}{num}" for chain, num, name in hotspot_residues)
print(f"\n  BindCraft hotspot string:\n  {bindcraft_hotspots}")

# ─── Step 4: Extract PD-1 chain A and save clean PDB ─────────────────────────

class ChainSelector(Select):
    """Selects only standard residues from a specific chain."""
    def __init__(self, chain_id):
        self.chain_id = chain_id

    def accept_chain(self, chain):
        return chain.id == self.chain_id

    def accept_residue(self, residue):
        # Exclude water molecules and HETATM ligands
        return residue.id[0] == " "

output_pdb = os.path.join(OUTPUT_DIR, "pd1_chain_A.pdb")
io = PDBIO()
io.set_structure(structure)
io.save(output_pdb, ChainSelector(PD1_CHAIN))
print(f"\nSaved clean PD-1 structure to: {output_pdb}")

# ─── Step 5: Save hotspot residues to file ────────────────────────────────────

hotspot_file = os.path.join(OUTPUT_DIR, "hotspot_residues.txt")
with open(hotspot_file, "w") as f:
    f.write("# PD-1 hotspot residues at the PD-1:PD-L1 interface\n")
    f.write(f"# PDB: {PDB_ID} | PD-1 chain: {PD1_CHAIN} | PD-L1 chain: {PDL1_CHAIN}\n")
    f.write(f"# Contact cutoff: {CONTACT_CUTOFF_A} Angstroms\n")
    f.write(f"# Total hotspots found: {len(hotspot_residues)}\n\n")
    f.write("# Full list (chain, residue number, amino acid):\n")
    for chain, num, name in hotspot_residues:
        f.write(f"{chain}{num}  ({name})\n")
    f.write(f"\n# BindCraft-formatted string (paste into hotspot_res field):\n")
    f.write(f"{bindcraft_hotspots}\n")

print(f"Saved hotspot residues to: {hotspot_file}")

# ─── Step 6: Print summary ────────────────────────────────────────────────────

pd1_residues = [r for r in pd1_chain if r.id[0] == " "]

print(f"""
╔══════════════════════════════════════════════════════════════╗
║                     PREPARATION COMPLETE                     ║
╠══════════════════════════════════════════════════════════════╣
║  PD-1 structure:   pd1_chain_A.pdb                          ║
║  Total residues:   {len(pd1_residues):<6}                                  ║
║  Hotspot residues: {len(hotspot_residues):<6}                                  ║
╠══════════════════════════════════════════════════════════════╣
║  NEXT STEP:                                                  ║
║  1. Upload pd1_chain_A.pdb to Colab                         ║
║  2. Use the hotspot string below in BindCraft:              ║
║                                                              ║
║  {bindcraft_hotspots[:60]:<60}║""")
if len(bindcraft_hotspots) > 60:
    print(f"║  {bindcraft_hotspots[60:120]:<60}║")
print(f"""╠══════════════════════════════════════════════════════════════╣
║  See: 02_bindcraft_colab/COLAB_INSTRUCTIONS.md              ║
╚══════════════════════════════════════════════════════════════╝
""")
