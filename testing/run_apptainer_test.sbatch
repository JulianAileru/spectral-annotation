#!/bin/bash
#SBATCH --job-name=spectral_smoke
#SBATCH --partition=small
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=slurm-%x-%j.out
# Usage: sbatch testing/run_apptainer_test.sbatch [script]   (default: smoke_apptainer.py; or test.py)
set -euo pipefail
module load apptainer
cd "$(dirname "$(readlink -f "$0")")/.."   # NB: under sbatch use SLURM_SUBMIT_DIR if this resolves to the spool dir
[[ -d src/spectral_annotation ]] || cd "$SLURM_SUBMIT_DIR"
export RUNTIME=apptainer
/proj/nrimetabolomics/users/jaileru/venvs/spectral_annotation/bin/python "testing/${1:-smoke_apptainer.py}"
