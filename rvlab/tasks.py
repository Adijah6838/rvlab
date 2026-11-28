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

def gcd_stream(d):
    out = bytearray()
    for i in range(0, len(d) - len(d) % 8, 8):
        a, b = struct.unpack_from("<II", d, i)
        out += struct.pack("<I", math.gcd(a, b))
    return bytes(out)

def fib_stream(d):
    out = bytearray()
    for (n,) in struct.iter_unpack("<I", d):
        a, b = 0, 1
        for _ in range(n):
            a, b = b, (a + b) & 0xFFFFFFFF
        out += struct.pack("<I", a)
    return bytes(out)

def memcpy_stream(d):
    out = bytearray()
    i = 0
    while i + 4 <= len(d):
        (ln,) = struct.unpack_from("<I", d, i)
        i += 4
        out += d[i:i+ln]
        i += ln
    return bytes(out)

def sort_stream(d):
    out = bytearray()
    i = 0
    while i + 4 <= len(d):
        (ln,) = struct.unpack_from("<I", d, i)
        i += 4
        vals = list(struct.unpack_from(f"<{ln}I", d, i)) if ln else []
        i += 4 * ln
        vals.sort()
        out += b"".join(struct.pack("<I", v) for v in vals)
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

def gen_gcd(rng):
    pairs = [(12, 18), (0, 5), (0, 0), (100, 10), (17, 13)]
    out = [words([a, b]) for a, b in pairs]
    for _ in range(20):
        a = rng.getrandbits(32)
        b = rng.getrandbits(32)
        out.append(words([a, b]))
    return out

def gen_fib(rng):
    vals = [0, 1, 2, 3, 5, 10, 20, 30, 40, 47]
    out = [words([v]) for v in vals]
    for _ in range(20):
        out.append(words([rng.randint(0, 47)]))
    return out

def gen_memcpy(rng):
    out = []
    for b in [b"", b"hello", b"a" * 100, bytes(range(256))]:
        out.append(struct.pack("<I", len(b)) + b)
    for _ in range(20):
        b = bytes(rng.randrange(256) for _ in range(rng.randint(0, 64)))
        out.append(struct.pack("<I", len(b)) + b)
    return out

def gen_sort(rng):
    out = []
    for vals in [[], [5], [3, 1, 2], [5, 4, 3, 2, 1], [1, 1, 1]]:
        out.append(struct.pack("<I", len(vals)) + b"".join(struct.pack("<I", v) for v in vals))
    for _ in range(20):
        n = rng.randint(0, 20)
        vals = [rng.getrandbits(32) for _ in range(n)]
        out.append(struct.pack("<I", n) + b"".join(struct.pack("<I", v) for v in vals))
    return out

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
    "gcd":      Task(gcd_stream, [words([12, 18, 0, 5])], gen_gcd, lambda n: 400 * (n // 8) + 300),
    "fib":      Task(fib_stream, [words([0, 1, 10, 20])], gen_fib, lambda n: 400 * (n // 4) + 300),
    "memcpy":   Task(memcpy_stream, [struct.pack("<I", 5) + b"hello"], gen_memcpy, lambda n: 100 * n + 300),
    "sort":     Task(sort_stream, [struct.pack("<IIII", 3, 3, 1, 2)], gen_sort, lambda n: 200 * n + 300),
}
