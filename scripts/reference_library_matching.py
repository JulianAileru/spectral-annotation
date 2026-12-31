from spectral_annotation.msp import MspFile
from spectral_annotation.mspepsearch import MSPepSearch, SearchAlgorithm, NistSpectralLibrary

# M1P
query = MspFile("/hickory/proj/nrimetabolomics/projects/UNC/repos/spectral-annotation/testing/input/lamotrigine_nist.msp", ion_mode="P")
search = MSPepSearch(
    query=query,
    libraries=[NistSpectralLibrary.NIST26_HRMSMS_1, NistSpectralLibrary.NIST26_HRMSMS_2],
    algorithm=SearchAlgorithm.IDENTITY_MSMS,
    runtime="apptainer",
    min_match_factor=0,
)
search.run("/hickory/proj/nrimetabolomics/projects/UNC/repos/spectral-annotation/testing/output-dec-31-2026/lamotrigine_results.txt", n_cores=4)