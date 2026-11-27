#!/usr/bin/env bash
set -euo pipefail
P="${1:?usage: new_project.sh <project-name>}"; B="$(cd "$(dirname "$0")/.." && pwd)/projects/$P"
for d in 01_References 02_Scripts 03_Original_Footage 04_AI_Generated 05_Motion_Graphics 06_Images 07_Audio 08_Project_Files 09_Renders 10_Final_Exports 11_Reports; do mkdir -p "$B/$d"; done
echo "created $B"
