"""Pianura, collina e montagna dal modello del terreno Copernicus GLO-90 (non comune per comune).
Regole:
- montagna: quota pari o sopra SOGLIA_MONTAGNA (ISTAT usa 600 m al Nord e 700 m al Centro-Sud);
- pianura: sotto quella quota e con dislivello entro RAGGIO_M (max - min) sotto DISLIVELLO_M;
- collina: il resto.
Poi si tolgono le macchie piu' piccole di MIN_KM2 e si trasforma in poligoni (lon/lat)."""
import glob
import math
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio import features
from scipy import ndimage
from shapely.geometry import shape
from shapely.ops import unary_union

CARTELLA = "/home/claude/dem/"
SOGLIA_MONTAGNA = 700
DISLIVELLO_M = 60
RAGGIO_M = 1000
MIN_KM2 = 3.0
FATTORE = 2  # da 90 m a 180 m


def fasce(area, soglia=SOGLIA_MONTAGNA, fattore=None):
    FATT = fattore or FATTORE
    minx, miny, maxx, maxy = area.bounds
    files = []
    for f in sorted(glob.glob(CARTELLA + "*.tif")):
        la = int(f.split("_N")[1][:2])
        lo = int(f.split("_E")[1][:3]) if "_E" in f else -int(f.split("_W")[1][:3])
        if la + 1 >= miny - 0.05 and la <= maxy + 0.05 and lo + 1 >= minx - 0.05 and lo <= maxx + 0.05:
            files.append(f)
    srcs = [rasterio.open(f) for f in files]
    dem, tr = merge(srcs, bounds=(minx - 0.02, miny - 0.02, maxx + 0.02, maxy + 0.02))
    for s in srcs:
        s.close()
    z = dem[0].astype("float32")
    z = z[: z.shape[0] // FATT * FATT, : z.shape[1] // FATT * FATT]
    z = z.reshape(z.shape[0] // FATT, FATT, z.shape[1] // FATT, FATT).mean(axis=(1, 3))
    tr = tr * tr.scale(FATT, FATT)
    lat = (miny + maxy) / 2
    px_m = abs(tr.a) * 111320 * math.cos(math.radians(lat))
    r = max(1, int(round(RAGGIO_M / px_m)))
    fp = np.zeros((2 * r + 1, 2 * r + 1), bool)
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    fp[yy * yy + xx * xx <= r * r] = True
    rilievo = ndimage.maximum_filter(z, footprint=fp) - ndimage.minimum_filter(z, footprint=fp)
    cls = np.full(z.shape, 2, "uint8")  # collina
    cls[(rilievo < DISLIVELLO_M) & (z < soglia)] = 3  # pianura
    cls[z >= soglia] = 1  # montagna
    cls = ndimage.median_filter(cls, size=5)
    px_km2 = (px_m / 1000) ** 2
    min_px = int(MIN_KM2 / px_km2)
    # macchie piccole: assegnate alla classe vicina prevalente
    for k in (3, 1, 2):
        lab, n = ndimage.label(cls == k)
        if n:
            dim = ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
            piccole = np.isin(lab, np.where(dim < min_px)[0] + 1)
            if piccole.any():
                vicino = ndimage.median_filter(np.where(piccole, 0, cls), size=9)
                cls[piccole] = np.where(vicino[piccole] == 0, 2, vicino[piccole])
    out = {}
    nomi = {1: "montagna", 2: "collina", 3: "pianura"}
    for k, nome in nomi.items():
        geoms = [shape(g) for g, v in features.shapes(cls, mask=(cls == k), transform=tr) if v == k]
        g = unary_union(geoms).intersection(area) if geoms else None
        if g is not None and not g.is_empty:
            out[nome] = g
    tot = sum(g.area for g in out.values())
    quote = {k: round(100 * g.area / tot, 1) for k, g in out.items()}
    return out, quote
