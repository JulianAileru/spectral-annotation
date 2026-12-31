#!/bin/bash

#SBATCH -n 1
#SBATCH --cpus-per-task=4
#SBATCH --mem=500G
#SBATCH -t 10:00:00
#SBATCH --mail-user=jaileru@unc.edu
#SBATCH --mail-type=END,FAIL

module load apptainer
source /hickory/proj/nrimetabolomics/projects/UNC/repos/spectral-annotation/.venv/bin/activate
uv run python reference_library_matching.py
