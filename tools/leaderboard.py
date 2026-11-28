import pathlib, sys
sys.path.insert(0, ".")
from rvlab.cli import grade
subs = sorted(pathlib.Path("submissions").glob("*.s"))
if not subs:
    print("No submissions yet. Drop a .s file in submissions/ like submissions/alice_crc16.s")
    print("Name format: <name>_<task>.s  e.g. alice_crc16.s")
    raise SystemExit(0)
for p in subs:
    parts = p.stem.split("_")
    task = parts[-1]
    name = "_".join(parts[:-1])
    try:
        r = grade(task, str(p))
        print(f"{name:15} {task:10} score={r['score']:.2f} diagnosis={r['diagnosis']}")
    except Exception as e:
        print(f"{name:15} {task:10} ERROR {e}")
