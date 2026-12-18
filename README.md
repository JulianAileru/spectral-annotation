# spectral-annotation

A pipeline for annotating MS/MS spectra against spectral libraries. Converts MSP spectral libraries to NIST binary format and searches query spectra using NIST MSPepSearch64 — driven from Python with Docker or Apptainer for cross-platform compatibility.

---

## Overview

```
MSP File  (any spectral library in MSP format)
    ↓  SpectralLibrary.build_nist_library  →  lib2nist-container
NIST Binary Library
    ↓  MSPepSearch.run  →  mspepsearch-container
TSV Results  (Unknown, Rank, Score, Dot Product, InChIKey, Formula, ...)
```

---

## Requirements

- Python 3.10+
- Docker (or Apptainer on HPC)
- NIST binary tools (`lib2nist64.exe`, `MSPepSearch64.exe`) — bundled as zipped binaries in `lib2nist-container/binaries/` and `mspepsearch-container/binaries/`; unpacked into each image at build time (see [lib2nist-container/README.md](lib2nist-container/README.md))

Python dependencies:

```
tqdm
```

---

## Project Structure

```
spectral-annotation/
├── src/
│   ├── msp.py              # Spectrum / MspFile / SpectralLibrary classes
│   ├── mspepsearch.py      # MSPepSearch wrapper, SearchAlgorithm + NistSpectralLibrary presets
│   └── libconverter.py     # lib2nist Wine wrapper (runs inside the container)
├── notebooks/              # MSPepSearch usage examples and library-building notebooks
├── testing/                # test.py + sample inputs/outputs used during development
├── example/                # small/medium/large sample query spectra and expected output
├── spectral_libraries/     # NIST-format libraries, laid out to match NistSpectralLibrary paths
│   ├── HMDB/               # open-access library data, tracked in git
│   ├── NIST26/             # NIST 26 reference libraries (hr_msms_nist, #2, #3, ...) — gitignored, not redistributable
│   ├── NIST23/             # NIST 23 reference libraries (MAINLIB, hr_msms_nist, #2, ...) — gitignored, not redistributable
│   └── NIST/               # libraries built locally via Step 1 — gitignored
├── lib2nist-container/     # Docker image for lib2nist64 (see its own README)
└── mspepsearch-container/  # Docker image for MSPepSearch64
```

`MspFile` parses several MSP field-name variants (NIST, Progenesis, Compound Discoverer, etc. — e.g. `precursor_mz`/`PrecursorMZ`, `rt`/`retention_time`, `adduct`/`precursor_type`) into a common `Spectrum` schema, so library and query files from different exporters can be mixed.

---

## Step 1 — Build NIST Library

```python
from src.msp import MspFile, SpectralLibrary

pos = MspFile("spectral_libraries/my_library_P.msp", ion_mode="P")
library = SpectralLibrary(
    library_name="my_library",
    runtime="docker",
    image="ghcr.io/julianaileru/spectral-annotation/nist-tools:latest",
    files=[pos],
)

library.build_nist_library(
    ion_mode="P",
    output_lib="spectral_libraries/NIST/my_library_P",
)
# Creates:  spectral_libraries/NIST/my_library_P/
#               PEAK.DBU, REGISTRY.INU, USER.DBU, ...
```

For container build instructions see [lib2nist-container/README.md](lib2nist-container/README.md).

---

## Step 2 — Search Query Spectra

`MSPepSearch` searches against one or more **`NistSpectralLibrary`** presets rather than arbitrary paths. Each member of the enum bundles the container mount path, the host path (relative to `spectral_libraries/`), ion mode, and whether it's an in-house library:

```python
class NistSpectralLibrary(Enum):
    MAINLIB,
    NIST26_HRMSMS_1, NIST26_HRMSMS_2, NIST26_HRMSMS_3,
    NIST23_HRMSMS_1, NIST23_HRMSMS_2,
    HMDB_POS, HMDB_NEG,
    TOXCAST_POS, GNPS_POS, MONA_POS,
    ENVIRONMENTAL_POS_1, DRUG_POS_2, MICROBIOME_POS_3,
    ENDOGENOUS_POS_4, FOODOME_POS_5, ...
```

A library built in Step 1 is searchable once its output directory matches one of these presets' `host_path` (or a new member is added to `src/mspepsearch.py` pointing at it).

```python
from src.msp import MspFile
from src.mspepsearch import MSPepSearch, SearchAlgorithm, NistSpectralLibrary

query = MspFile("example/INPUT/small_msms_spectrum_example.msp", ion_mode="P")

search = MSPepSearch(
    query=query,
    libraries=[NistSpectralLibrary.NIST26_HRMSMS_1, NistSpectralLibrary.NIST26_HRMSMS_2, NistSpectralLibrary.NIST26_HRMSMS_3],
    algorithm=SearchAlgorithm.IDENTITY_MSMS,
    runtime="docker",
    min_match_factor=500,
)

search.run("example/OUTPUT/results.txt", n_cores=4)
```

Results are written as a tab-separated file with three leading comment lines (`>`) followed by the column header, readable with pandas:

```python
import pandas as pd
df = pd.read_table("example/OUTPUT/results.txt", sep="\t", header=3)
```

Output columns include: `Unknown`, `uInChIKey`, `Precursor m/z`, `Rank`, `Library`, `Id`, `Mass`, `Delta(m/z)`, `DeltaMW`, `Lib Precursor m/z`, `Lib MW`, `Score`, `Dot Product`, `Prob(%)`, `Rev-Dot`, `PSS-Dot`, `NumMP`, `Charge`, `Formula`, `Prec.Type`, `CE`, `InChIKey`, `Nreps`.

---

## Search Algorithms

| Algorithm | Description | Status |
|---|---|---|
| `IDENTITY_MSMS` | Hybrid identity search for LC-MS/MS data | Implemented — precursor (ppm) + fragment (ppm) tolerances applied |
| `IDENTITY_HIRES` | High-resolution identity search | Implemented — same precursor/fragment ppm tolerances as `IDENTITY_MSMS` |
| `SIMILARITY_MSMS_HYBRID` | Hybrid similarity search | Implemented — same precursor/fragment ppm tolerances as `IDENTITY_MSMS` |
| `SIMILARITY_MSMS_EI` | Electron-ionization similarity search | **Not implemented** — raises `NotImplementedError` if selected |

All implemented algorithms pass tolerances to MSPepSearch as **ppm** windows (`/ZPPM`, `/ZIPPM`, `/MPPM`), not Da.

### Key parameters

| Parameter | Default | Description |
|---|---|---|
| `precursor_mz_tol` | `5` ppm | Precursor mass tolerance |
| `fragment_mz_tol` | `15` ppm | Fragment ion tolerance |
| `ignore_precursor_mz_tol` | `5` ppm | Window around the precursor excluded from fragment matching |
| `max_hits` | `100` | Maximum hits reported per query spectrum |
| `min_match_factor` | `500` | Minimum match factor (0–999) to report a hit |
| `return_best_hits_only` | `False` | Emit only the top-ranked hit per spectrum |

---

## Parallel Search

`MSPepSearch.run(output_path, n_cores=N)` splits the query into `N` equal chunks, launches `N` container instances concurrently via `ThreadPoolExecutor`, and merges the results into a single output file. A tqdm progress bar tracks chunk completion.

---

## HPC (Apptainer / Longleaf)

Set `runtime="apptainer"` and point `image` at a `.sif` file. See [lib2nist-container/README.md](lib2nist-container/README.md) for instructions on building the SIF and running on Longleaf SLURM.

---

## Notes

- **NIST version:** use the `NIST26_HRMSMS_*` members for NIST 26 (three parts) or `NIST23_HRMSMS_*` for NIST 23 (two parts). Pass every part of a version, or the search covers only some of its spectra. The two versions can't be combined in one search (`ValueError`), and the `Library` column reads `hr_msms_nist[#n]` for both, so record the version in the output filename.
- Searchable libraries are limited to the presets defined in `NistSpectralLibrary` (`src/mspepsearch.py`); add a new enum member (container path, host path, ion mode, in-house flag) to make another built library searchable.
- `SIMILARITY_MSMS_EI` is defined as a preset but not yet wired up — selecting it raises `NotImplementedError`.
