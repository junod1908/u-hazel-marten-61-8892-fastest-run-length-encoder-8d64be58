"""Adaptive run-length encoder for one line of lowercase letters.

Reads the only file in /input (<id>.in) and writes the encoding to
/output/<id>.out: every maximal run of the same letter becomes that
letter followed by the run length in decimal (aaabbc -> a3b2c1).

No single method is fastest on every shape of line, so a small sample
from the start, middle and end picks between three C-heavy strategies:

* a single run is answered from its length alone;
* a line with no repeated letter is interleaved with "1"s by strided
  bytearray slice assignment;
* a line where few runs repeat is joined with "1"s (every run starts
  life as letter+1) and one regex pass then fixes the longer runs;
* anything else is walked once with itertools.groupby, appending the
  letter and a cached count string per run.
"""

import os
import re
from itertools import groupby

# Cached decimal strings for the common small run lengths.
COUNTS = [str(i) for i in range(256)]

# In a "letter1letter1..." string, a maximal block of the same letter
# repeated with its provisional count of 1: a run of length >= 2.
LONG_RUN = re.compile(r"(?P<c>.)1(?:(?P=c)1)+")
DOUBLE = re.compile(r"(.)\1")
ANY_RUN = re.compile(r"(.)\1*")
REPEATED_RUN = re.compile(r"(.)\1+")


def encode_groupby(text):
    """One groupby pass; appends letter and count as separate pieces."""
    pieces = []
    append = pieces.append
    counts = COUNTS
    for letter, group in groupby(text):
        n = len(list(group))
        append(letter)
        append(counts[n] if n < 256 else str(n))
    return "".join(pieces).encode()


def encode_join(text):
    """Join with provisional 1s, then regex-fix the runs of length >= 2."""
    joined = "1".join(text) + "1"
    fixed = LONG_RUN.sub(lambda m: m[1] + str(len(m[0]) // 2), joined)
    return fixed.encode()


def encode(data):
    """Encode the raw input bytes (line end already stripped)."""
    n = len(data)
    if n == 0:
        return b""
    if n < 4096:
        return encode_groupby(data.decode())

    sample = data[:2048] + data[n // 2 : n // 2 + 2048] + data[-2048:]
    if sample.count(sample[:1]) == len(sample):
        # The sample is one letter throughout: either the whole line is
        # a single run, or long runs dominate and groupby is safest.
        if data.count(data[:1]) == n:
            return data[:1] + str(n).encode()
        return encode_groupby(data.decode())

    text = data.decode()
    sample_text = sample.decode()
    runs = len(ANY_RUN.findall(sample_text))
    repeated = len(REPEATED_RUN.findall(sample_text))
    if repeated == 0 and not DOUBLE.search(text):
        # Every run has length 1: interleave the letters with "1"s.
        # (A repeated run in the sample already proves a double exists,
        # so the full-line search only runs when the sample is clean.)
        out = bytearray(2 * n)
        out[0::2] = data
        out[1::2] = b"1" * n
        return bytes(out)
    # Join-and-fix pays one regex callback per repeated run, so it wins
    # only when repeated runs are a small share and runs stay short.
    if repeated / runs < 0.32 and len(sample_text) / runs < 2.5:
        return encode_join(text)
    return encode_groupby(text)


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as fh:
        data = fh.read().rstrip(b"\r\n")
    stem = name[:-3] if name.endswith(".in") else name
    with open("/output/" + stem + ".out", "wb") as fh:
        fh.write(encode(data))


if __name__ == "__main__":
    main()
