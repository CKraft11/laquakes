#!/usr/bin/env python3
"""Cut the Southern California window out of the USGS global hybrid Vs30 mosaic.

Source: Heath et al. (2020), USGS global Vs30 mosaic (includes the California map of
Thompson et al.), https://earthquake.usgs.gov/data/vs30/
Reads only the needed HDF5 chunks over HTTP range requests (~7 MB, not 610 MB).
Needs: pip install h5py numpy requests

Output data/vs30.bin: uint8, row-major, north row first, 30 arc-second cells.
Vs30 (m/s) = 100 + 4 * byte. Grid origin and size are in VS30 in index.html.
"""
import io, pathlib, sys
import h5py, numpy as np, requests

URL = "https://apps.usgs.gov/shakemap_geodata/vs30/global_vs30.grd"
LON1, LON2, LAT1, LAT2 = -120.8, -114.4, 32.4, 36.0
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "vs30.bin"

class RangeFile(io.RawIOBase):
    B = 1 << 20
    def __init__(self, url):
        self.url, self.pos, self.cache, self.s = url, 0, {}, requests.Session()
        self.size = int(self.s.head(url, allow_redirects=True).headers["content-length"])
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos
    def _block(self, i):
        if i not in self.cache:
            r = self.s.get(self.url, headers={"Range": f"bytes={i*self.B}-{min(self.size, (i+1)*self.B)-1}"})
            r.raise_for_status()
            self.cache[i] = r.content
        return self.cache[i]
    def readinto(self, b):
        n = min(len(b), self.size - self.pos)
        if n <= 0: return 0
        out, q = bytearray(), self.pos
        while len(out) < n:
            i = q // self.B
            chunk = self._block(i)[q - i*self.B:][: n - len(out)]
            out += chunk; q += len(chunk)
        b[:n] = out; self.pos += n
        return n

def main():
    h = h5py.File(RangeFile(URL), "r")
    lon, lat = h["lon"][:], h["lat"][:]
    i0, i1 = np.searchsorted(lon, LON1), np.searchsorted(lon, LON2)
    j0, j1 = np.searchsorted(lat, LAT1), np.searchsorted(lat, LAT2)
    z = h["z"][j0:j1, i0:i1][::-1]          # north row first
    q = np.clip(np.rint((np.nan_to_num(z, nan=600) - 100) / 4), 0, 255).astype(np.uint8)
    OUT.write_bytes(q.tobytes())
    print(f"rows {z.shape[0]} cols {z.shape[1]} lon0 {lon[i0]:.6f} latN {lat[j1-1]:.6f} -> {OUT}")
    sys.stdout.flush()

if __name__ == "__main__":
    main()
