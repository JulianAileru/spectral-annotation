from pathlib import Path
import sys,os
import time
sys.path.append(os.path.abspath(r"C:\Users\jaileru\Projects\spectral-annotation"))
from src.msp import MspFile, SpectralLibrary
from src.mspepsearch import MSPepSearch,SearchAlgorithm,NistSpectralLibrary


query = MspFile(r"C:\Users\jaileru\Projects\spectral-annotation\example\INPUT\large_msms_spectrum_example.msp",ion_mode='P')
print(len(query))
obj = MSPepSearch(query=query,
            libraries=[NistSpectralLibrary.NIST26_HRMSMS_1,
                       NistSpectralLibrary.NIST26_HRMSMS_2,
                       NistSpectralLibrary.NIST26_HRMSMS_3,
                       NistSpectralLibrary.HMDB_POS],
            runtime='docker',
            algorithm=SearchAlgorithm.IDENTITY_MSMS,
            min_match_factor=100
            )

# TEST 1: Confirm Output of small_msms_spectrum_example corresponds with R impl (Completed)
# TEST 2: Confirm NIST HR-MS/MS Libraries work for Search along with HMDB (Completed)
# TEST 3: Confirm Parallel Function works on large msp files (Completed,n=50722)

start_time = time.perf_counter()
obj.run(output_path="example/TEST/large_msms_example_IDENTITY_MSMS.txt",n_cores=4)
end_time = time.perf_counter()

print(end_time - start_time)