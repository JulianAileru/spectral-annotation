# Minimal end-to-end check of the Apptainer runtime: one small query against the NIST HR-MS/MS libraries.
import os, sys, time
from pathlib import Path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(REPO_ROOT / "src"))
from spectral_annotation.mspepsearch import MSPepSearch, SearchAlgorithm, NistSpectralLibrary
from spectral_annotation.msp import MspFile

out = REPO_ROOT / "testing" / "output" / "smoke_apptainer.txt"
out.parent.mkdir(exist_ok=True)
query = MspFile(str(REPO_ROOT / "example/INPUT/small_msms_spectrum_example.msp"), ion_mode="P")
search = MSPepSearch(
    query=query,
    libraries=[NistSpectralLibrary.NIST26_HRMSMS_1, NistSpectralLibrary.NIST26_HRMSMS_2, NistSpectralLibrary.NIST26_HRMSMS_3],
    algorithm=SearchAlgorithm.IDENTITY_MSMS,
    runtime="apptainer",
    min_match_factor=500,
)
t0 = time.time()
search.run(str(out), n_cores=1)
print(f"done in {time.time()-t0:.1f}s -> {out}")
