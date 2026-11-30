"""Make a deterministic printed-text OCR test image with no imaging dependency."""
from pathlib import Path
import struct
import zlib
font={
'P':['11110','10001','10001','11110','10000','10000','10000'],
'R':['11110','10001','10001','11110','10100','10010','10001'],
'O':['01110','10001','10001','10001','10001','10001','01110'],
'T':['11111','00100','00100','00100','00100','00100','00100'],
'E':['11111','10000','10000','11110','10000','10000','11111'],
'C':['01111','10000','10000','10000','10000','10000','01111'],
'S':['01111','10000','10000','01110','00001','00001','11110'],
'A':['01110','10001','10001','11111','10001','10001','10001'],
'F':['11111','10000','10000','11110','10000','10000','10000'],
'Y':['10001','10001','01010','00100','00100','00100','00100'],
' ':['00000']*7}
width,height=900,140;pixels=[bytearray([255])*width for _ in range(height)];scale=8
for n,c in enumerate('PROTECT SAFETY'):
 for y,row in enumerate(font[c]):
  for x,value in enumerate(row):
   if value=='1':
    for dy in range(scale):
     for dx in range(scale): pixels[40+y*scale+dy][40+n*6*scale+x*scale+dx]=0

def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
raw=b''.join(b'\x00'+bytes(row) for row in pixels)
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
Path('examples/printed-note.png').write_bytes(png)
