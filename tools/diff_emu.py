import subprocess, pathlib, tempfile, json
from rvlab.asm import assemble, harness
from rvlab.tasks import TASKS
prog = assemble(harness() + chr(10) + pathlib.Path("reference/crc16.s").read_text())
task = TASKS["crc16"]
for inp_bytes in task.public:
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "prog.bin").write_bytes(prog)
    (d / "in.bin").write_bytes(inp_bytes)
    r = subprocess.run(["emu/target/release/emu.exe", str(d / "prog.bin"), "--input", str(d / "in.bin")], capture_output=True, text=True)
    g = subprocess.run(["emu_go/emu_go.exe", str(d / "prog.bin"), "--input", str(d / "in.bin")], capture_output=True, text=True)
    print("input:", inp_bytes)
    print("rust:", r.stdout.strip())
    print("go  :", g.stdout.strip())
    print("MATCH" if r.stdout == g.stdout else "DIFF")
