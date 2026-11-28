import json, pathlib, random, subprocess, sys, tempfile, os
from .asm import assemble, harness, AsmError
from .tasks import TASKS

# Windows: cargo builds emu.exe, Linux: emu
EMU = "emu/target/release/emu.exe" if os.path.exists("emu/target/release/emu.exe") else "emu/target/release/emu"
STACK_LIMIT = 256
W = {"public": .15, "hidden": .35, "abi": .20, "perf": .20, "stack": .10}

def run_emu(prog, data, max_cycles, emu=EMU):
    with tempfile.NamedTemporaryFile(suffix=".in", delete=False) as f:
        f.write(data); f.flush()
        fname = f.name
    try:
        p = subprocess.run([emu, str(prog), "--input", fname, "--max-cycles", str(max_cycles)],
                           capture_output=True, text=True, timeout=60)
    finally:
        try: os.unlink(fname)
        except OSError: pass
    return json.loads(p.stdout)

def first_diff(got: str, want: str) -> int:
    n = min(len(got), len(want))
    return next((i // 2 for i in range(0, n, 2) if got[i:i + 2] != want[i:i + 2]), n // 2)

def diagnose(rows):
    d = []
    for r in [r for r in rows if not r["ok"]][:3]:
        if r["fault"]: d.append(f"fault_{r['fault']} ({r['group']}, input {r['in']})")
        elif not r["got"]: d.append(f"no_output ({r['group']}, input {r['in']})")
        else: d.append(f"wrong_output: first differing byte #{first_diff(r['got'], r['want'])} "
                       f"(input {r['in']}, got {r['got'][:24]}, want {r['want'][:24]})")
    if any(r["exit"] == 99 for r in rows): d.append("abi_violation: callee-saved register (s0-s11) clobbered")
    if any(r["exit"] == 98 for r in rows): d.append("abi_violation: sp not restored on return")
    if any(r["exit"] not in (0, 98, 99) for r in rows): d.append("wrong_return_value: solve must return a0 = 0")
    slow = [r for r in rows if r["cycles"] > r["budget"]]
    if slow: d.append(f"perf_budget: {slow[0]['cycles']} cycles > {slow[0]['budget']} (n={slow[0]['n']})")
    if any(r["min_sp"] < 0x10000 - STACK_LIMIT for r in rows): d.append("stack_overuse")
    return list(dict.fromkeys(d)) or ["none"]

def grade(task_id, cand_path, seed=1, emu=EMU):
    T = TASKS[task_id]
    try:
        prog = pathlib.Path(tempfile.mkdtemp()) / "prog.bin"
        prog.write_bytes(assemble(harness() + "\n" + pathlib.Path(cand_path).read_text()))
    except AsmError as e:
        return {"task": task_id, "cand": str(cand_path), "score": 0.0, "lens": {k: 0.0 for k in W},
                "diagnosis": [f"does_not_assemble: {e}"]}
    rng, rows = random.Random(seed), []
    for grp, cases in (("public", T.public), ("hidden", T.hidden(rng))):
        for data in cases:
            budget = T.budget(len(data)); want = T.golden(data)
            r = run_emu(prog, data, budget * 4, emu)
            rows.append({"group": grp, "n": len(data), "in": data[:12].hex(), "got": r["output"],
                         "want": want.hex(), "ok": r["output"] == want.hex() and r["fault"] is None,
                         "exit": r["exit"], "fault": r["fault"], "cycles": r["cycles"],
                         "budget": budget, "min_sp": r["min_sp"]})
    frac = lambda f, rs: sum(map(f, rs)) / max(1, len(rs))
    lens = {"public": frac(lambda r: r["ok"], [r for r in rows if r["group"] == "public"]),
            "hidden": frac(lambda r: r["ok"], [r for r in rows if r["group"] == "hidden"]),
            "abi": frac(lambda r: r["exit"] == 0, rows),
            "perf": frac(lambda r: r["cycles"] <= r["budget"] and r["fault"] != "max_cycles", rows),
            "stack": frac(lambda r: r["min_sp"] >= 0x10000 - STACK_LIMIT, rows)}
    return {"task": task_id, "cand": str(cand_path), "lens": lens,
            "score": round(sum(W[k] * v for k, v in lens.items()), 4), "diagnosis": diagnose(rows)}

if __name__ == "__main__":
    assert sys.argv[1] == "grade"
    print(json.dumps(grade(sys.argv[2], sys.argv[3])))