"""Self-contained host and bare-metal reference gates, no flash target."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "build"
CORE = ["driver/link.c", "service/vision.c"]
FLAGS = ["-std=c11", "-g", "-Wall", "-Wextra", "-Werror", "-I."]


def tool(*names):
    for name in names:
        p = shutil.which(name)
        if p:
            return str(Path(p).absolute())
    raise ValueError("missing " + "/".join(names))


def run(*cmd):
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        text=True,
        encoding="utf8",
        errors="replace",
        stdout=subprocess.PIPE,
        timeout=45,
        check=True,
    )
    return result.stdout


def host():
    cc = tool(os.getenv("HOST_CC", "gcc"), "clang", "cc")
    for name in ("check", "replay"):
        dest = OUT / (name + (".exe" if os.name == "nt" else ""))
        run(cc, *FLAGS, *CORE, "test/fake.c", f"test/{name}.c", "-o", dest)
        print(
            run(dest) if name == "check" else run(sys.executable, "bridge.py", dest),
            end="",
        )


def arm(args):
    elf = OUT / "vision.elf"
    cc = tool("clang")
    ld = tool("ld.lld")
    objects = []
    for src in [*CORE, "app/main.c", "mcu/sim.c"]:
        obj = OUT / (Path(src).stem + ".o")
        run(
            cc,
            "--target=arm-none-eabi",
            "-mcpu=cortex-m3",
            "-mthumb",
            "-ffreestanding",
            "-fno-builtin",
            "-Og",
            *FLAGS,
            "-c",
            src,
            "-o",
            obj,
        )
        objects.append(obj)
    run(
        ld,
        "-flavor",
        "gnu",
        "-m",
        "armelf",
        "-T",
        "mcu/reference.ld",
        "-Map=build/vision.map",
        *objects,
        "-o",
        elf,
    )
    stats = run(tool("llvm-size"), elf)
    text, data, bss = map(int, stats.splitlines()[-1].split()[:3])
    used = {"flash": text + data, "ram_static": data + bss}
    if used["flash"] > args.flash or used["ram_static"] + 2048 > args.ram:
        raise ValueError(f"budget exceeded {used}, stack reserve 2048")
    symbols = {
        s[2]: int(s[0], 16)
        for line in run(tool("llvm-nm"), elf).splitlines()
        if len(s := line.split()) == 3 and s[2] in {"feed", "mailbox", "reset"}
    }
    digest = hashlib.sha256(elf.read_bytes()).hexdigest()
    report = dict(
        used,
        stack_reserve=2048,
        sha256=digest,
        symbols=symbols,
        compiler=run(cc, "--version").splitlines()[0],
        hardware_tested=False,
    )
    (OUT / "build.json").write_text(json.dumps(report, indent=2), "utf8")
    snapshot = {
        "synthetic": True,
        "core": "cortex-m3",
        "elf_sha256": digest,
        "exc_return": "0xfffffff9",
        "cfsr": "0x02000000",
        "hfsr": "0x40000000",
        "frame": [0, 0, 0, 0, 0, 0, symbols["feed"], "0x01000000"],
    }
    (OUT / "synthetic.json").write_text(json.dumps(snapshot, indent=2), "utf8")
    print(json.dumps(report))
    if args.emulate:
        emulate(elf, symbols)


def emulate(elf, symbols):
    from unicorn import UC_ARCH_ARM, UC_MODE_MCLASS, UC_MODE_THUMB, Uc
    from unicorn.arm_const import UC_ARM_REG_SP

    binary = OUT / "sim.bin"
    run(tool("llvm-objcopy"), "-O", "binary", elf, binary)
    data = binary.read_bytes()
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    cpu.mem_map(0x08000000, 65536)
    cpu.mem_write(0x08000000, data)
    cpu.mem_map(0x20000000, 20480)
    cpu.mem_write(0x20000000, b"\xcc" * 20480)
    cpu.reg_write(UC_ARM_REG_SP, int.from_bytes(data[:4], "little"))
    cpu.emu_start(int.from_bytes(data[4:8], "little"), 0, count=10000)
    actual = int.from_bytes(cpu.mem_read(symbols["mailbox"], 4), "little")
    print(f"emulated ACK {actual:#010x}")
    if actual != 0xAC002A01:
        raise ValueError("wrong MCU mailbox")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["host", "arm", "ci"], default="ci", nargs="?")
    parser.add_argument("--emulate", action="store_true")
    parser.add_argument("--flash", type=int, default=65536)
    parser.add_argument("--ram", type=int, default=20480)
    args = parser.parse_args()
    if args.emulate and args.mode == "host":
        parser.error("emulation requires arm or ci")
    if OUT.resolve() != OUT:
        raise ValueError("linked build directory")
    OUT.mkdir(exist_ok=True)
    if any(p.resolve() != p for p in OUT.iterdir()):
        raise ValueError("linked output")
    print(run(sys.executable, "-X", "utf8", "tools/layers.py", ROOT), end="")
    if args.mode != "arm":
        host()
        print(run(sys.executable, "check_trace.py", "test/simulated.jsonl"), end="")
    if args.mode != "host":
        arm(args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, ImportError, OSError, subprocess.SubprocessError) as exc:
        if getattr(exc, "stdout", None):
            print(exc.stdout)
        sys.exit(str(exc))
