#!/bin/bash

#SBATCH -n 1
#SBATCH --cpus-per-task=4
#SBATCH --mem=100G
#SBATCH -t 01:00:00
#SBATCH --mail-user=jaileru@unc.edu
#SBATCH --mail-type=END,FAIL

source /hickory/proj/nrimetabolomics/projects/UNC/repos/spectral-annotation/.venv/bin/activate
uv run python write_batch_effect_corrected_msp.py
