# Imports
import sys,os
from pathlib import Path
REPO_ROOT = Path(os.path.abspath(__file__)).parent.parent
sys.path.append(os.path.join(REPO_ROOT, "src"))
from spectral_annotation.mspepsearch import *
from spectral_annotation.msp import *
import pandas as pd
import time

RUNTIME = os.environ.get("RUNTIME", "docker")  # 'docker' or 'apptainer'
os.makedirs(rf"{REPO_ROOT}/testing/output", exist_ok=True)

# Query
query = MspFile(rf"{REPO_ROOT}/testing/input/spectra_in_nist_samples.msp",ion_mode='P')

# IDENTITY_MSMS
obj = MSPepSearch(query=query,
            libraries=[NistSpectralLibrary.NIST26_HRMSMS_1,NistSpectralLibrary.NIST26_HRMSMS_2,NistSpectralLibrary.NIST26_HRMSMS_3],
            runtime=RUNTIME,
            algorithm=SearchAlgorithm.IDENTITY_MSMS,
            min_match_factor=0,
            return_best_hits_only=True
            )
t0 = time.time(); print(f"[IDENTITY_MSMS] start: {time.strftime('%H:%M:%S', time.localtime(t0))}")
obj.run(output_path=rf"{REPO_ROOT}/testing/output/nist_results_IDENTITY_MSMS_mspepsearchpy.txt",n_cores=4)
t1 = time.time(); print(f"[IDENTITY_MSMS] end: {time.strftime('%H:%M:%S', time.localtime(t1))}  elapsed: {t1-t0:.1f}s")

# # IDENTITY_HIRES
# obj = MSPepSearch(query=query,
#             libraries=[NistSpectralLibrary.NIST26_HRMSMS_1,NistSpectralLibrary.NIST26_HRMSMS_2,NistSpectralLibrary.NIST26_HRMSMS_3],
#             runtime='docker',
#             algorithm=SearchAlgorithm.IDENTITY_HIRES,
#             min_match_factor=0,
#             return_best_hits_only=True
#             )
# t0 = time.time(); print(f"[IDENTITY_HIRES] start: {time.strftime('%H:%M:%S', time.localtime(t0))}")
# obj.run(output_path=rf"{REPO_ROOT}/testing/output/nist_results_IDENTITY_HIRES_mspepsearchpy.txt",n_cores=4)
# t1 = time.time(); print(f"[IDENTITY_HIRES] end: {time.strftime('%H:%M:%S', time.localtime(t1))}  elapsed: {t1-t0:.1f}s")

# # SIMILARITY_MSMS_HYBRID
# obj = MSPepSearch(query=query,
#             libraries=[NistSpectralLibrary.NIST26_HRMSMS_1,NistSpectralLibrary.NIST26_HRMSMS_2,NistSpectralLibrary.NIST26_HRMSMS_3],
#             runtime='docker',
#             algorithm=SearchAlgorithm.SIMILARITY_MSMS_HYBRID,
#             min_match_factor=0,
#             return_best_hits_only=True
#             )
# t0 = time.time(); print(f"[SIMILARITY_MSMS_HYBRID] start: {time.strftime('%H:%M:%S', time.localtime(t0))}")
# obj.run(output_path=rf"{REPO_ROOT}/testing/output/nist_results_SIMILARITY_MSMS_HYBRID_mspepsearchpy.txt",n_cores=4)
# t1 = time.time(); print(f"[SIMILARITY_MSMS_HYBRID] end: {time.strftime('%H:%M:%S', time.localtime(t1))}  elapsed: {t1-t0:.1f}s")

