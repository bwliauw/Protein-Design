"""
prerun_check.py
---------------
Validates that everything is ready before you run BindCraft in Colab.
Run this locally before opening Colab.

Usage:
  python3 prerun_check.py
"""

import os
import json
from Bio import PDB

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PREP_DIR = os.path.join(BASE, "01_target_preparation", "PD1")
COLAB_DIR = os.path.dirname(os.path.abspath(__file__))

checks_passed = 0
checks_total = 0

def check(label, condition, detail=""):
    global checks_passed, checks_total
    checks_total += 1
    status = "PASS" if condition else "FAIL"
    symbol = "✓" if condition else "✗"
    print(f"  [{status}] {symbol}  {label}")
    if detail:
        print(f"         {detail}")
    if condition:
        checks_passed += 1
    return condition

print("=" * 60)
print("  BindCraft Pre-Run Checklist")
print("=" * 60)

# ─── Check 1: PDB file exists ─────────────────────────────────
pdb_path = os.path.join(PREP_DIR, "pd1_chain_A.pdb")
print("\n1. Input files")
check("pd1_chain_A.pdb exists", os.path.exists(pdb_path),
      f"Path: {pdb_path}")

# ─── Check 2: PDB file is valid and has reasonable size ──────
if os.path.exists(pdb_path):
    parser = PDB.PDBParser(QUIET=True)
    structure = parser.get_structure("PD1", pdb_path)
    model = structure[0]
    chains = list(model.get_chains())
    residues = [r for c in chains for r in c if r.id[0] == " "]

    check("PDB has exactly 1 chain", len(chains) == 1,
          f"Found {len(chains)} chain(s): {[c.id for c in chains]}")
    check("PDB has 100-150 residues (expected ~115)", 100 <= len(residues) <= 150,
          f"Found {len(residues)} residues")
else:
    check("PDB is valid", False, "File not found — run prepare_target.py first")
    check("PDB has correct residue count", False)

# ─── Check 3: Hotspot file exists ────────────────────────────
hotspot_path = os.path.join(PREP_DIR, "hotspot_residues.txt")
check("hotspot_residues.txt exists", os.path.exists(hotspot_path))

if os.path.exists(hotspot_path):
    with open(hotspot_path) as f:
        content = f.read()
    # Find the BindCraft-formatted line
    bindcraft_line = [l for l in content.splitlines() if l.startswith("A") and "," in l]
    has_hotspots = len(bindcraft_line) > 0
    check("Hotspot file contains BindCraft-formatted residues", has_hotspots,
          f"Hotspot string: {bindcraft_line[0][:60]}..." if has_hotspots else "")

# ─── Check 4: Params JSON ────────────────────────────────────
print("\n2. Parameters")
params_path = os.path.join(COLAB_DIR, "bindcraft_pd1_params.json")
check("bindcraft_pd1_params.json exists", os.path.exists(params_path))

if os.path.exists(params_path):
    with open(params_path) as f:
        params = json.load(f)

    required_keys = ["hotspot_res", "binder_length", "num_designs", "num_seqs",
                     "pLDDT_threshold", "iPTM_threshold", "PAE_threshold"]
    for key in required_keys:
        check(f"Parameter '{key}' present", key in params,
              f"Value: {params.get(key, 'MISSING')}")

# ─── Summary ──────────────────────────────────────────────────
print("\n" + "=" * 60)
if checks_passed == checks_total:
    print(f"  ALL CHECKS PASSED ({checks_passed}/{checks_total})")
    print()
    print("  You are ready to run BindCraft in Colab!")
    print("  Follow: 02_bindcraft_colab/COLAB_INSTRUCTIONS.md")
    print()
    if os.path.exists(params_path):
        with open(params_path) as f:
            params = json.load(f)
        print("  Copy these into the Colab parameter form:")
        print(f"    target_pdb:   /content/pd1_chain_A.pdb")
        print(f"    hotspot_res:  {params['hotspot_res'][:60]}")
        if len(params['hotspot_res']) > 60:
            print(f"                  {params['hotspot_res'][60:]}")
        print(f"    binder_length: {params['binder_length']}")
        print(f"    num_designs:   {params['num_designs']}")
        print(f"    num_seqs:      {params['num_seqs']}")
else:
    print(f"  {checks_total - checks_passed} CHECK(S) FAILED ({checks_passed}/{checks_total})")
    print()
    print("  Fix the issues above, then re-run this script.")
    print("  If files are missing: run 01_target_preparation/prepare_target.py first.")
print("=" * 60)
