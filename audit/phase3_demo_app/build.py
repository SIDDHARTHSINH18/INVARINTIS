"""Build step: byte-compile the package and write a build manifest (a real
build artifact, timestamped and hash-stamped) to build/."""
import compileall
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src" / "tasktracker"
BUILD_DIR = ROOT / "build"


def main() -> int:
    ok = compileall.compile_dir(str(SRC), quiet=1)
    files = sorted(p.relative_to(SRC) for p in SRC.rglob("*.py"))
    manifest = {
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "compile_ok": bool(ok),
        "source_files": {
            str(f): hashlib.sha256((SRC / f).read_bytes()).hexdigest() for f in files
        },
    }
    BUILD_DIR.mkdir(exist_ok=True)
    (BUILD_DIR / "build_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
