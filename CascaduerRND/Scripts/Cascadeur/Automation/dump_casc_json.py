# -*- coding: utf-8 -*-
"""casc(zip, zstd method 93) 내부 JSON 엔트리 덤프 (읽기 전용 정찰). 임시/Local."""
import zipfile, sys, json, struct
try:
    import zstandard
    _d = zstandard.ZstdDecompressor()
except ImportError:
    _d = None

casc = sys.argv[1]
entries = sys.argv[2:] or ["tool/auto_physics.json", "scene/timeline/timeline.json"]
z = zipfile.ZipFile(casc)

def read_entry(e):
    info = z.getinfo(e)
    if info.compress_type == 93:  # zstd
        with open(casc, "rb") as fh:
            fh.seek(info.header_offset)
            hdr = fh.read(30)
            nlen, elen = struct.unpack("<HH", hdr[26:30])
            fh.seek(info.header_offset + 30 + nlen + elen)
            comp = fh.read(info.compress_size)
        return _d.decompress(comp, max_output_size=info.file_size)
    return z.read(e)

for e in entries:
    print("=" * 72); print(e); print("=" * 72)
    raw = read_entry(e).decode("utf-8", errors="replace")
    try:
        print(json.dumps(json.loads(raw), ensure_ascii=False, indent=1))
    except Exception:
        print(raw)
