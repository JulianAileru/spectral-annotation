import sys,os
sys.path.append(os.path.abspath(r'Q:\\spectral-annotation'))
from src.mspepsearch import *
from src.msp import *

query = MspFile(r"Q:\\spectral-annotation\\testing\\input\\lamotrigine_hmdb.msp",ion_mode='P')
obj = MSPepSearch(query=query,
            libraries=[NistSpectralLibrary.HMDB_POS],
            runtime='docker',
            algorithm=SearchAlgorithm.IDENTITY_MSMS,
            min_match_factor=100
            )

#obj.run(output_path="testing/output/mspepsearchpy_lamotrigine_hmdb_test.txt")
print(" ".join(obj._build_container_cmd(output_path="testing/output/mspepsearchpy_lamotrigine_hmdb_test.txt")))

