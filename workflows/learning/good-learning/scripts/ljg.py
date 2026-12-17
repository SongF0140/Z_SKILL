"""Verify the pinned teaching material and print only the chosen lesson method."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "ljg"
METHODS = {
    "ljg-read": [],
    "ljg-learn": [],
    "ljg-teach": [],
    "ljg-mechanism": ["Workflows/DiscoverMechanism.md"],
    "ljg-map": ["Workflows/Map.md"],
}


def load(method=None, base=BASE):
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    names = ([f"{method}/{f}" for f in ["method.md", *METHODS[method]]] if method
             else [f"{key}/{f}" for key in METHODS for f in ["method.md", *METHODS[key]]] +
             ["ljg-map/Examples.md", "LICENSE"])
    parts = []
    for name in names:
        content = (base / name).read_text(encoding="utf-8")
        if hashlib.sha256(content.encode()).hexdigest() != manifest["files"][name]["local_sha256"]:
            raise ValueError(f"文件摘要变化，请复核 {name}")
        parts.append(content)
    if not method:
        return f"{manifest['revision']} · {len(METHODS)} 项方法，{len(names)} 个文件校验一致"
    return "\n\n".join(parts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=[*METHODS, "check"])
    args = parser.parse_args()
    try:
        print(load(None if args.method == "check" else args.method))
    except (OSError, KeyError, ValueError) as exc:
        sys.exit(f"无法加载方法 · {exc}")
