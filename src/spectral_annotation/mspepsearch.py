from dataclasses import dataclass
from pathlib import Path
import sys, os, tempfile, concurrent.futures
from .msp import MspFile, SpectralLibrary
from .runtime import REPO_ROOT, container_prefix, default_image
from typing import Optional, Literal
import subprocess
from enum import Enum
from tqdm import tqdm

class SearchAlgorithm(Enum):
    """
    Preset search configurations for MSPepSearch64.exe.

    Each member bundles the positional flag string passed to MSPepSearch and
    whether the algorithm supports high-resolution fragment matching.

    Members:
        IDENTITY_MSMS: Hybrid identity search with precursor and fragment filtering.
        IDENTITY_HIRES: High-resolution identity search (fragment tolerance only, no precursor window).
        SIMILARITY_MSMS_HYBRID: Hybrid similarity search with precursor and fragment filtering.
        SIMILARITY_MSMS_EI: Electron-ionization similarity search (no precursor filter).
    """

    IDENTITY_MSMS          = ("azlGmi", True)
    IDENTITY_HIRES         = ("aulGdi", True)
    SIMILARITY_MSMS_HYBRID = ("aylGdi", True)
    SIMILARITY_MSMS_EI     = ("Md", False)

    def __init__(self, flags: str, hires: bool):
        self.flags = flags
        self.hires = hires
class NistSpectralLibrary(Enum):
    #                         container path                       host path (relative to REPO_ROOT/spectral_libraries/)  ion_mode  inhouse
    # -- Public/Proprietary Libraries --
    # NIST23 and NIST26 share container paths (the mount name is what MSPepSearch reports in the
    # "Library" column), so they cannot be combined in one search. Pass every part of a version.
    MAINLIB         = ("/spectral_libraries/MAINLIB",              "NIST23/MAINLIB",            "P",   False)
    NIST26_HRMSMS_1 = ("/spectral_libraries/hr_msms_nist",         "NIST26/hr_msms_nist",       None,  False)
    NIST26_HRMSMS_2 = ("/spectral_libraries/hr_msms_nist#2",       "NIST26/hr_msms_nist#2",     None,  False)
    NIST26_HRMSMS_3 = ("/spectral_libraries/hr_msms_nist#3",       "NIST26/hr_msms_nist#3",     None,  False)
    NIST23_HRMSMS_1 = ("/spectral_libraries/hr_msms_nist",         "NIST23/hr_msms_nist",       None,  False)
    NIST23_HRMSMS_2 = ("/spectral_libraries/hr_msms_nist#2",       "NIST23/hr_msms_nist#2",     None,  False)
    HMDB_POS        = ("/spectral_libraries/HMDB_POS_EXP_NIST_LIB","HMDB/HMDB_POS_EXP_NIST_LIB","P",  False)
    HMDB_NEG        = ("/spectral_libraries/HMDB_NEG_EXP_NIST_LIB","HMDB/HMDB_NEG_EXP_NIST_LIB","N",  False)
    TOXCAST_POS     = ("/spectral_libraries/TOXCAST_POS",          "TOXCAST/TOXCAST_POS",       "P",   False)
    GNPS_POS        = ("/spectral_libraries/GNPS_POS",             "GNPS/GNPS_POS",             "P",   False)
    MONA_POS        = ("/spectral_libraries/MONA_POS",             "MONA/MONA_POS",             "P",   False)

    # -- Inhouse Libraries --
    ENVIRONMENTAL_POS_1  = ("/spectral_libraries/ENVIRONMENTAL_POS_1", "Inhouse/ENVIRONMENT_POS_1", "P",   True)
    DRUG_POS_2         = ("/spectral_libraries/DRUG_POS_2",        "Inhouse/DRUG_POS_2",        "P",   True)
    MICROBIOME_POS_3   = ("/spectral_libraries/MICROBIOME_POS_3",  "Inhouse/MICROBIOME_POS_3",  "P",   True)
    ENDOGENOUS_POS_4   = ("/spectral_libraries/ENDOGENOUS_POS_4",  "Inhouse/ENDOGENOUS_POS_4",  "P",   True)
    FOODOME_POS_5      = ("/spectral_libraries/FOODOME_POS_5",     "Inhouse/FOODOME_POS_5",     "P",   True)

    def __init__(self, path: str, host_path: str, ion_mode: Literal["P","N",None], inhouse: bool):
        self.path = Path(path)
        self.host_path = Path(host_path)  # relative to REPO_ROOT/spectral_libraries/
        self.ion_mode = ion_mode
        self.inhouse = inhouse  # if inhouse, retention time error can be computed




class MSPepSearch:
    """
    Run NIST MSPepSearch64.exe against one or more spectral libraries via a container.

    Supports parallel chunked searches: the query file is split into ``n_cores`` chunks,
    each searched in a separate container instance, and results are concatenated
    preserving the original TSV header.

    Args:
        query: MSP file of spectra to search.
        libraries: NistSpectralLibrary holding the reference Library in NIST Format.
        algorithm: Search preset (see SearchAlgorithm).
        runtime: Container runtime — ``'docker'`` or ``'apptainer'``.
        verbose: Print a tqdm progress bar during parallel runs.
        return_best_hits_only: Emit only the top-ranked hit per query spectrum.
        precursor_mz_tol: Precursor mass tolerance in ppm.
        fragment_mz_tol: Fragment ion tolerance in ppm.
        ignore_precursor_mz_tol: Window (ppm) around the precursor to exclude from fragment matching.
        max_hits: Maximum library hits to report per query spectrum.
        min_match_factor: Minimum match factor (0–999) for a hit to be reported.
        image: Container image tag (Docker) or path to ``.sif`` (Apptainer).
    """

    def __init__(
        self,
        query: MspFile,
        libraries: list[NistSpectralLibrary],
        algorithm: SearchAlgorithm,
        runtime: Literal["docker", "apptainer"] = "docker",
        verbose: bool = True,
        return_best_hits_only: bool = False,
        precursor_mz_tol: float = 5,
        fragment_mz_tol: float = 15,
        ignore_precursor_mz_tol: float = 5,
        max_hits: int = 100,
        min_match_factor: int = 500,
        image: Optional[str] = None,
    ):
        self.query = query
        self.libraries = libraries
        self.algorithm = algorithm
        self.runtime = runtime
        self.verbose = verbose
        self.return_best_hits_only = return_best_hits_only
        self.precursor_mz_tol = precursor_mz_tol
        self.ignore_precursor_mz_tol = ignore_precursor_mz_tol
        self.fragment_mz_tol = fragment_mz_tol
        self.max_hits = max_hits
        self.min_match_factor = min_match_factor
        self.image = image or default_image("mspepsearch", runtime)


    def _build_positional_flags(self) -> str:
        """Return the algorithm's MSPepSearch positional flag string."""
        return self.algorithm.flags

    def _build_cmd(self, input_path: str, output_path: str, lib_in_mem: bool = True) -> list[str]:
        """
        Construct the MSPepSearch64.exe command for execution inside the container.

        Args:
            input_path: Container-side path to the input MSP file.
            output_path: Container-side path for the tab-separated results file.
            lib_in_mem: Load libraries into RAM before searching (faster for large query files).
        """
        cmd = ["run_with_wine_prefix.sh", "wine64", "/opt/mspepsearch/MSPepSearch64.exe", self._build_positional_flags()]
        cmd += ["/INP", input_path]
        for lib in self.libraries:
            if lib == NistSpectralLibrary.MAINLIB:
                cmd += ["/MAIN", lib.path.as_posix()]
            else:
                cmd += ["/LIB", lib.path.as_posix()]
        if lib_in_mem:
            cmd += ["/LibInMem"]

        if self.algorithm.name == "IDENTITY_MSMS":
            cmd += ["/ZPPM", str(self.precursor_mz_tol)]
            cmd += ["/ZIPPM",str(self.ignore_precursor_mz_tol)]
            cmd += ["/MPPM", str(self.fragment_mz_tol)]
        elif self.algorithm.name == "IDENTITY_HIRES":
            cmd += ["/MPPM",str(self.fragment_mz_tol)]
            cmd += ["/ZPPM", str(self.precursor_mz_tol)]
            cmd += ["/ZIPPM",str(self.ignore_precursor_mz_tol)]
        elif self.algorithm.name == "SIMILARITY_MSMS_HYBRID":
            cmd += ["/ZPPM", str(self.precursor_mz_tol)]
            cmd += ["/ZIPPM",str(self.ignore_precursor_mz_tol)]
            cmd += ["/MPPM", str(self.fragment_mz_tol)]
        elif self.algorithm.name == 'SIMILARITY_MSMS_EI':
            raise NotImplementedError
        else:
            raise ValueError("Algorithm Not Found")
        
        
        #cmd += ["/MatchPolarity"]
        #cmd += ["/MatchCharge"]
        cmd += ["/OUTTAB", output_path]
        cmd += ["/HITS", str(self.max_hits)]
        cmd += ["/All"]
        cmd += ["/MinMF", str(self.min_match_factor)]
        cmd += ["/OutPrecursorMZ",
                "/OutDeltaPrecursorMZ",
                "/OutPrecursorType",
                "/OutMW",
                "/OutDeltaMW",
                "/OutChemForm",
                "/OutIK",
                "/OutCE",
                "/OutRevMF",
                "/OutRRevMF",
                "/OutNumMP"]
        if self.return_best_hits_only:
            cmd += ["/OutBestHitsOnly"]

        return cmd

    @staticmethod
    def _to_docker_path(path: str) -> str:
        """Convert a host path to the format Docker expects for the current environment.

        - MSYS2 (Windows, MSYSTEM set): /c/foo  — MSYS_NO_PATHCONV prevents further conversion
        - Native Windows (PowerShell/CMD): C:/foo — forward-slash form Docker Desktop accepts
        - Linux / macOS: unchanged POSIX path
        """
        p = Path(os.path.abspath(path))
        if sys.platform == "win32":
            if os.environ.get("MSYSTEM"):  # running inside MSYS2 / Git Bash
                drive, rest = os.path.splitdrive(str(p))
                return "/" + drive[0].lower() + rest.replace("\\", "/")
            return p.as_posix()  # C:/Users/... for PowerShell / CMD
        return str(p)

    def _build_container_cmd(self, output_path: str) -> list[str]:
        """Build the full Docker/Apptainer command with all volume bindings and the MSPepSearch sub-command."""
        input_file = Path(os.path.abspath(str(self.query.path)))
        input_dir = self._to_docker_path(str(input_file.parent))
        output_dir = self._to_docker_path(str(Path(os.path.abspath(output_path)).parent))
        lib_binds = []
        seen_container_paths = {}
        for lib in self.libraries:
            host_lib = self._to_docker_path(str(REPO_ROOT / "spectral_libraries" / lib.host_path))
            container_lib = lib.path.as_posix()
            if container_lib in seen_container_paths:
                if seen_container_paths[container_lib] != host_lib:
                    raise ValueError(f"Conflicting host paths for container mount {container_lib}")
                continue
            seen_container_paths[container_lib] = host_lib
            lib_binds.append(f"{host_lib}:{container_lib}")

        input_bind = f"{input_dir}:/work/input"
        output_bind = f"{output_dir}:/work/output"
        container_input = f"/work/input/{input_file.name}"
        container_output = "/work/output/" + Path(os.path.abspath(output_path)).name

        mspepsearch_cmd = self._build_cmd(container_input, container_output)

        container_cmd = container_prefix(self.runtime, self.image, [input_bind, output_bind, *lib_binds])
        return container_cmd + mspepsearch_cmd

    def run(self, output_path: str, n_cores: int = 1) -> None:
        """
        Execute the spectral search and write results to ``output_path``.

        For ``n_cores > 1`` the query is split into chunks, each searched in a separate
        container instance via ThreadPoolExecutor, and results are concatenated preserving
        the original TSV header.

        Args:
            output_path: Destination for the tab-separated results file.
            n_cores: Number of parallel container workers.
        """
        if n_cores == 1:
            self._run_single(output_path)
            return

        chunks = self.query.chunk(n_cores)
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            chunk_inputs = []
            for i, chunk in enumerate(chunks):
                p = tmpdir_path / f"chunk_{i}.msp"
                p.write_text(chunk.to_msp())
                chunk_inputs.append(p)

            chunk_outputs = [tmpdir_path / f"OUTLIB_{i}" for i in range(len(chunks))]

            def _run_chunk(i: int) -> None:
                worker = MSPepSearch(
                    query=MspFile(path=chunk_inputs[i], ion_mode=self.query.ion_mode),
                    libraries=self.libraries,
                    algorithm=self.algorithm,
                    runtime=self.runtime,
                    verbose=self.verbose,
                    return_best_hits_only=self.return_best_hits_only,
                    precursor_mz_tol=self.precursor_mz_tol,
                    ignore_precursor_mz_tol=self.ignore_precursor_mz_tol,
                    fragment_mz_tol=self.fragment_mz_tol,
                    max_hits=self.max_hits,
                    min_match_factor=self.min_match_factor,
                    image=self.image,
                )
                worker._run_single(str(chunk_outputs[i]))

            with concurrent.futures.ThreadPoolExecutor(max_workers=len(chunks)) as executor:
                futures = [executor.submit(_run_chunk, i) for i in range(len(chunks))]
                with tqdm(total=len(chunks), desc="searching", unit="chunk") as pbar:
                    for f in concurrent.futures.as_completed(futures):
                        f.result()
                        pbar.update(1)

            self._concat_outlib(chunk_outputs, Path(output_path))

    def _run_single(self, output_path: str) -> None:
        """Execute a single-container MSPepSearch run and write results to ``output_path``."""
        cmd = self._build_container_cmd(output_path)
        env = os.environ.copy()
        env["MSYS_NO_PATHCONV"] = "1"
        env["MSYS2_ARG_CONV_EXCL"] = "*"
        subprocess.run(cmd, check=True, env=env)

    @staticmethod
    def _concat_outlib(chunk_outputs: list[Path], output_path: Path) -> None:
        """
        Concatenate per-chunk TSV result files into a single output file.

        The comment header and column header from the first chunk are preserved;
        subsequent chunks contribute only data rows.
        """
        with open(output_path, "w") as out:
            for i, chunk_out in enumerate(chunk_outputs):
                with open(chunk_out) as f:
                    lines = f.readlines()
                if i == 0:
                    out.writelines(lines)
                else:
                    data = [l for l in lines if not l.startswith(">")]
                    out.writelines(data[1:])  # data[0] is the TSV column header
