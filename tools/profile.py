import subprocess, pathlib, tempfile, json
from rvlab.asm import assemble, harness
from rvlab.tasks import TASKS
for name in ["crc16", "isqrt", "utoa", "lineedit"]:
    cand = pathlib.Path(f"reference/{name}.s")
    if not cand.exists():
        print(name, "missing")
        continue
    prog = assemble(harness() + chr(10) + cand.read_text())
    task = TASKS[name]
    total_c = total_i = 0
    worst = 0
    for inp in task.public:
        d = pathlib.Path(tempfile.mkdtemp())
        (d / "prog.bin").write_bytes(prog)
        (d / "in.bin").write_bytes(inp)
        r = subprocess.run(["emu/target/release/emu.exe", str(d / "prog.bin"), "--input", str(d / "in.bin")], capture_output=True, text=True)
        j = json.loads(r.stdout)
        total_c += j["cycles"]
        total_i += j["instret"]
        worst = max(worst, j["cycles"])
    print(f"{name:10} public cycles={total_c} instret={total_i} worst={worst}")
