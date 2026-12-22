#!/bin/sh
# Uso: sh pcb/verificar.sh trasera   (genera, ERC, DRC y render)
set -e
K="C:/Program Files/KiCad/10.0/bin"; cd "$(dirname "$0")"
"$K/python.exe" "gen_$1.py" 2>/dev/null
cd "$1"
"$K/kicad-cli.exe" sch erc --severity-all -o erc.rpt "$1.kicad_sch" >/dev/null
"$K/kicad-cli.exe" pcb drc --severity-all --schematic-parity -o drc.rpt "$1.kicad_pcb"
grep "ERC messages" erc.rpt
echo "DRC errores: $(grep -c '; error' drc.rpt || true)  avisos: $(grep -c '; warning' drc.rpt || true)"
grep '^\[' drc.rpt | sort | uniq -c | sort -rn
grep -A3 '; error' drc.rpt | grep '@' | grep -v Zone || true
"$K/kicad-cli.exe" pcb render --side top --width 2000 --height 800 --zoom 2 -o top.png "$1.kicad_pcb" >/dev/null
