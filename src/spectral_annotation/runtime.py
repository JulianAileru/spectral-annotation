import os
import shutil
from pathlib import Path
from typing import Literal

REPO_ROOT = Path(__file__).resolve().parents[2]

# Apptainer images are not tracked in git (too large). Build/pull them into this directory,
# or point SPECTRAL_ANNOTATION_SIF_DIR at a shared location (e.g. on /proj or /work).
SIF_DIR = Path(os.environ.get("SPECTRAL_ANNOTATION_SIF_DIR", REPO_ROOT / "containers"))

DOCKER_IMAGES = {
    "nist-tools": "ghcr.io/julianaileru/spectral-annotation/nist-tools:latest",
    "mspepsearch": "ghcr.io/julianaileru/spectral-annotation/mspepsearch:latest",
}


def default_image(name: str, runtime: Literal["docker", "apptainer"]) -> str:
    """Return the default image reference for ``name`` (``nist-tools`` or ``mspepsearch``)."""
    if runtime == "docker":
        return DOCKER_IMAGES[name]
    return str(SIF_DIR / f"{name}.sif")


def container_prefix(runtime: Literal["docker", "apptainer"], image: str, binds: list[str]) -> list[str]:
    """Build the ``docker run`` / ``apptainer exec`` prefix (through the image argument)."""
    if runtime == "docker":
        cmd = ["docker", "run", "--rm", "--platform", "linux/amd64"]
        for bind in binds:
            cmd += ["-v", bind]
        return cmd + [image]

    if shutil.which("apptainer") is None:
        raise RuntimeError("apptainer not found on PATH — run `module load apptainer` first")
    if "://" not in image and not Path(image).is_file():
        raise FileNotFoundError(
            f"Apptainer image not found: {image}. Build or pull the .sif, or set "
            "SPECTRAL_ANNOTATION_SIF_DIR / pass image=... explicitly."
        )
    # --cleanenv: keep host DISPLAY/TMPDIR/WINE* from leaking in (breaks the xvfb + Wine prefix helper).
    cmd = ["apptainer", "exec", "--cleanenv", "--env", "TMPDIR=/tmp"]
    for bind in binds:
        cmd += ["--bind", bind]
    return cmd + [image]
