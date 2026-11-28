import math, struct
from dataclasses import dataclass
from typing import Callable

def crc16(d: bytes) -> bytes:
    c = 0xFFFF
    for b in d:
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return bytes([c >> 8, c & 255])

def isqrt_stream(d):
    return b"".join(struct.pack("<H", math.isqrt(v)) for (v,) in struct.iter_unpack("<I", d))

def utoa_stream(d):
    return b"".join(f"{v}\n".encode() for (v,) in struct.iter_unpack("<I", d))

def lineedit(d):
    out, buf = bytearray(), bytearray()
    for b in d:
        if b == 8: buf = buf[:-1]
        elif b == 10: out += buf + b"\n"; buf = bytearray()
        elif len(buf) < 16: buf.append(b)
    return bytes(out)

def words(vals): return b"".join(struct.pack("<I", v & 0xFFFFFFFF) for v in vals)
def _rb(rng, n): return bytes(rng.randrange(256) for _ in range(n))

EDGE32 = [0, 1, 2, 3, 4, 9, 10, 15, 16, 99, 100, 65535, 65536, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF,
          4294836225, 4294836224, 1000000000, 999999999, 2147483648]

def gen_crc(rng):
    return ([b"\x00", b"\xff" * 256, bytes(range(256)) * 3]
            + [_rb(rng, rng.choice([1, 2, 3, 7, 64, 255, 1000])) for _ in range(25)])

def gen_words(rng):
    sq = [rng.randrange(65536) for _ in range(10)]
    return ([words([v]) for v in EDGE32]
            + [words([rng.getrandbits(32) for _ in range(rng.randint(1, 20))]) for _ in range(20)]
            + [words([s * s for s in sq]), words([max(0, s * s - 1) for s in sq])])

def gen_lines(rng):
    edge = [b"\n", b"\x08\x08\n", b"a" * 20 + b"\n", b"a" * 16 + b"\x08\x08b\n", b"abc", b"ab\x08\x08\x08c\n", b"\n\n\n"]
    return edge + [bytes(rng.choice([97, 98, 99, 100, 8, 10, 10]) for _ in range(rng.randint(1, 80))) for _ in range(30)]

@dataclass
class Task:
    golden: Callable
    public: list
    hidden: Callable
    budget: Callable

TASKS = {
    "crc16":    Task(crc16, [b"", b"123456789"], gen_crc, lambda n: 120 * n + 300),
    "isqrt":    Task(isqrt_stream, [words([0, 1, 16, 17])], gen_words, lambda n: 400 * (n // 4) + 300),
    "utoa":     Task(utoa_stream, [words([0, 7, 123])], gen_words, lambda n: 700 * (n // 4) + 300),
    "lineedit": Task(lineedit, [b"hi\n", b"ab\x08c\n"], gen_lines, lambda n: 60 * n + 300),
}