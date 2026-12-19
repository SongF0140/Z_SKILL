"""A YOLO adapter and Qt-ready sample. No device or third-party dependencies."""

import subprocess
import sys


def encode(seq, label, confidence):
    if not 0 <= confidence <= 1:
        raise ValueError("confidence must be within 0..1")
    body = bytes([165, 90, seq, label, int(confidence * 100 + 0.5)])
    crc = 0
    for b in body:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ (7 if crc & 128 else 0)) & 255
    return body + bytes([crc])


if __name__ == "__main__":
    high = encode(42, 3, 0.90)
    low = encode(43, 3, 0.63)
    bad = high[:-1] + bytes([high[-1] ^ 1])
    data = "".join(f"1 {b:02x}\n" for b in high + bad + low)
    result = subprocess.run(
        [sys.argv[1]], input=data, text=True, capture_output=True, check=True
    )
    print(high.hex(" "), low.hex(" "))
    print(result.stdout, end="")
    if result.stdout.splitlines() != ["ACK 42 1", "ACK 43 0"]:
        raise SystemExit("unexpected replies")
