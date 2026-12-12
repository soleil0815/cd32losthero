"""0.70: Speicherbedarf des Programms pruefen (alle Hunks; A1200 ohne Fast-RAM laedt alles ins Chip-RAM).
0.68 lief mit 1930832 Bytes knapp; 0.70 mit 1965804 meldete 'not enough memory'. Grenze mit Reserve."""
import struct, sys
LIMIT = 1900000
d = open(sys.argv[1], "rb").read(); p = 0
def L():
    global p
    v = struct.unpack(">I", d[p:p + 4])[0]; p += 4; return v
L()
while L() != 0:
    pass
n = L(); fi = L(); la = L()
sizes = [(L() & 0x3fffffff) * 4 for _ in range(la - fi + 1)]
tot = sum(sizes)
# 0.164: ein leerer Hunk (z. B. eine Section ohne Inhalt) brachte den Start auf dem CD32 durcheinander - das Spiel
# sprang sofort in einen spaeten Abschnitt. Leere Hunks sind daher verboten.
if 0 in sizes:
    print(f"FEHLER: leerer Hunk Nr. {sizes.index(0)} - leere section entfernen")
    sys.exit(1)
print(f"Speicherbedarf {tot} Bytes (Grenze {LIMIT})")
if tot > LIMIT:
    print("FEHLER: zu gross - auf dem A1200 mit 2 MB kommt 'not enough memory'")
    sys.exit(1)
