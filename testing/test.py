import sys,os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src.mspepsearch import *
from src.msp import *
import pandas as pd

query = MspFile(r"C:\Users\jaileru\Projects\spectral-annotation\testing\input\lamotrigine_hmdb.msp",ion_mode='P')
obj = MSPepSearch(query=query,
            libraries=[NistSpectralLibrary.HMDB_POS,NistSpectralLibrary.NISTHRMSMS_1,NistSpectralLibrary.NISTHRMSMS_2],
            runtime='docker',
            algorithm=SearchAlgorithm.IDENTITY_MSMS,
            min_match_factor=100,
            return_best_hits_only=True
            )
#print(" ".join(obj._build_container_cmd(output_path="testing/output/mspepsearchpy_lamotrigine_hmdb_test.txt")))
obj.run(output_path="testing/output/mspepsearchpy_lamotrigine_hmdb_test_best_hit_only_include_nist_libraries.txt")
df = pd.read_table("testing/output/mspepsearchpy_lamotrigine_hmdb_test_best_hit_only_include_nist_libraries.txt",sep='\t',header=3)
print(df.columns)

print(df[["Unknown","uID","Library","Score","Dot Product","Prob(%)","Rev-Dot","PSS-Dot",'CE']])



