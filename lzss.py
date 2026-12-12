"""Einfaches LZSS fuer die Leveldaten (Entpacker in 68k: lz_unpack in main.s).
Format: je Steuerbyte 8 Eintraege (Bit 7 zuerst): 1 = Literal-Byte, 0 = Verweis aus 2 Bytes:
  Byte A = Laenge-3 (4 Bit, oben) | Abstand-1 Bits 11..8, Byte B = Abstand-1 Bits 7..0 (Abstand 1..4096, Laenge 3..18)."""


def pack(data):
    n = len(data); out = bytearray(); i = 0
    heads = {}
    while i < n:
        ctrl_pos = len(out); out.append(0); ctrl = 0
        for bit in range(8):
            if i >= n:
                break
            best_l = 0; best_o = 0
            if i + 2 < n:
                key = data[i:i + 3]
                for p in reversed(heads.get(key, [])[-48:]):
                    if i - p > 4096:
                        break
                    l = 3
                    while l < 18 and i + l < n and data[p + l] == data[i + l]:
                        l += 1
                    if l > best_l:
                        best_l, best_o = l, i - p
                        if l == 18:
                            break
            if best_l >= 3:
                out.append(((best_l - 3) << 4) | ((best_o - 1) >> 8)); out.append((best_o - 1) & 255)
                for k in range(best_l):
                    if i + k + 2 < n:
                        heads.setdefault(data[i + k:i + k + 3], []).append(i + k)
                i += best_l
            else:
                ctrl |= 0x80 >> bit; out.append(data[i])
                if i + 2 < n:
                    heads.setdefault(data[i:i + 3], []).append(i)
                i += 1
        out[ctrl_pos] = ctrl
    return bytes(out)


def unpack(src, n):
    out = bytearray(); i = 0
    while len(out) < n:
        ctrl = src[i]; i += 1
        for bit in range(8):
            if len(out) >= n:
                break
            if ctrl & (0x80 >> bit):
                out.append(src[i]); i += 1
            else:
                a, b = src[i], src[i + 1]; i += 2
                l = (a >> 4) + 3; o = (((a & 15) << 8) | b) + 1
                for _ in range(l):
                    out.append(out[-o])
    return bytes(out)


if __name__ == "__main__":
    import sys, time
    for f in sys.argv[1:]:
        d = open(f, "rb").read(); t = time.time(); p = pack(d)
        assert unpack(p, len(d)) == d
        print(f, len(d), "->", len(p), "%.0f%%" % (100 * len(p) / len(d)), "%.1fs" % (time.time() - t))
