"""Summe der Programmabschnitte (Chip und beliebig) einer Amiga-Hunk-Datei"""
import struct, sys
d = open(sys.argv[1], "rb").read()
n, first, last = struct.unpack(">III", d[8:20]); o = 20
tot = {"chip": 0, "other": 0}
for i in range(last - first + 1):
    v = struct.unpack(">I", d[o:o + 4])[0]; o += 4
    tot["chip" if v & 0x40000000 else "other"] += (v & 0x3fffffff) * 4
print(sys.argv[1], tot, "gesamt", tot["chip"] + tot["other"])
