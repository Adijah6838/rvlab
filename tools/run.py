import subprocess, pathlib, tempfile, sys, json
from rvlab.asm import assemble, harness
prog_src = pathlib.Path(sys.argv[1]).read_text()
prog = assemble(harness() + chr(10) + prog_src)
d = pathlib.Path(tempfile.mkdtemp())
(d / "prog.bin").write_bytes(prog)
inp = b""
if len(sys.argv) > 2:
    inp = pathlib.Path(sys.argv[2]).read_bytes()
(d / "in.bin").write_bytes(inp)
emu = sys.argv[3] if len(sys.argv) > 3 else "emu/target/release/emu.exe"
r = subprocess.run([emu, str(d / "prog.bin"), "--input", str(d / "in.bin")], capture_output=True, text=True)
print(r.stdout.strip())
print(r.stderr.strip())
