# RVLAB — RISC-V Lab

RISC-V emulator, assembler, grader, and reference tasks in Python + Rust + Go.

Repo: https://github.com/Adijah6838/rvlab

## Status
- Day 1 Core: DONE — crc16 scores 1.0
- Day 2 Go Emu: DONE — Rust == Go byte-for-byte
- All 4 reference tasks: 1.0 (crc16, isqrt, utoa, lineedit)
- Mutation gate: 11/11 killed
- CI: pytest + grade + mutate + diff_emu

## Quickstart (PowerShell)
```powershell
cargo build --release --manifest-path emu/Cargo.toml
python -m rvlab.cli grade crc16 reference/crc16.s
$env:PYTHONPATH = '.'
python tools/mutate_asm.py
python tools/diff_emu.py
python tools/profile.py