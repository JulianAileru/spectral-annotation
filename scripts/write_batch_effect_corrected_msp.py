import sys, os 
from spectral_annotation.msp import MspFile
from spectral_annotation.mspepsearch import MSPepSearch, SearchAlgorithm, NistSpectralLibrary
import pandas as pd
import numpy as np 
import glob
import re

msp = glob.glob("/proj/nrimetabolomics/users/jaileru/NPH-Nov-2026/annotations/M*/*_alignment.msp",recursive=True)
msp = sorted(
    msp,
    key=lambda x: int(re.search(r'\d+', os.path.basename(x)).group())
)

batch_correct_files = glob.glob("/proj/nrimetabolomics/users/jaileru/NPH-Nov-2026/annotations/M*/*_RSD_Filter.csv",recursive=True)
batch_correct_files = sorted(
    batch_correct_files,
    key=lambda x: int(re.search(r'\d+', os.path.basename(x)).group())
)
print(msp)
print(batch_correct_files)
for msp_path, csv_path in zip(msp, batch_correct_files):
    # Feature names are the CSV column headers (first column is the sample index)
    kept_features = set(pd.read_csv(csv_path, nrows=0).columns[1:])

    ion_mode = "P"  # all four files are MS1+ features
    msp_file = MspFile(msp_path, ion_mode)

    # Keep every spectrum (MS2 scan) whose feature Name is in the batch-corrected CSV
    filtered = [s for s in msp_file.spectra if s.Name in kept_features]

    out_path = msp_path.replace(".msp", "_batch_corrected.msp")
    with open(out_path, "w") as f:
        f.write(MspFile(path=None, ion_mode=ion_mode, spectra=filtered).to_msp())

    print(f"{os.path.basename(msp_path)}: {len(msp_file)} -> {len(filtered)} spectra, "
          f"{len({s.Name for s in msp_file.spectra})} -> {len({s.Name for s in filtered})} features "
          f"(CSV has {len(kept_features)}) -> {out_path}")