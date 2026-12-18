"""Check a captured Modbus RTU function 03 exchange. No device I/O."""
import argparse
import sys


def crc16(data: bytes) -> int:
    value = 0xFFFF
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0xA001 if value & 1 else 0)
    return value


def payload(text: str, label: str) -> bytes:
    try:
        frame = bytes.fromhex(text)
    except ValueError as exc:
        raise ValueError(f"{label}需要完整十六进制字节") from exc
    if not 5 <= len(frame) <= 256:
        raise ValueError(f"{label}长度异常")
    if crc16(frame[:-2]) != int.from_bytes(frame[-2:], "little"):
        raise ValueError(f"{label} CRC 错误")
    return frame[:-2]


def inspect(request: str, response: str) -> tuple[int, str]:
    req = payload(request, "请求")
    if len(req) != 6 or not 1 <= req[0] <= 247 or req[1] != 3:
        raise ValueError("仅支持站号 1–247 的单播功能码 03 请求")
    start = int.from_bytes(req[2:4], "big")
    count = int.from_bytes(req[4:6], "big")
    if not 1 <= count <= 125 or start + count > 65536:
        raise ValueError("请求数量或地址范围越界")
    reply = payload(response, "响应")
    if reply[0] != req[0]:
        raise ValueError("响应站号不匹配")
    if reply[1] == 0x83:
        if len(reply) != 3:
            raise ValueError("异常响应长度错误")
        return 1, f"站号 {req[0]}，异常码 {reply[2]:02X}"
    if reply[1] != 3:
        raise ValueError("响应功能码不匹配")
    if reply[2] != count * 2 or len(reply) != 3 + count * 2:
        raise ValueError("响应字节数与请求数量或实际长度不一致")
    values = [int.from_bytes(reply[i:i + 2], "big") for i in range(3, len(reply), 2)]
    return 0, f"站号 {req[0]}，起始偏移 {start}，原始值 {values}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", help="请求帧，含 CRC")
    parser.add_argument("response", help="响应帧，含 CRC")
    args = parser.parse_args()
    try:
        code, message = inspect(args.request, args.response)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    print(message)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
