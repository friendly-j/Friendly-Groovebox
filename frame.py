"""Encode raw LCD output from the simulator as a native-resolution PNG."""
import struct,zlib,sys
from pathlib import Path
def chunk(t,b):
    return struct.pack(">I",len(b))+t+b+struct.pack(">I",zlib.crc32(t+b))
for arg in sys.argv[1:]:
    p=Path(arg)
    pixels=struct.unpack(">57600H",p.read_bytes())
    raw=bytearray()
    for i,v in enumerate(pixels):
        if i%240==0:raw.append(0)
        raw.extend(((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31))
    p.with_suffix(".png").write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",240,240,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
