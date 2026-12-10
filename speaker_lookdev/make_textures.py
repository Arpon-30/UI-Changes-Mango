"""
Generate tileable PBR maps that match the reference speaker:
a matte charcoal powder-coat with a fine, raised labyrinth (maze-like) emboss,
plus a woven fibre cone and a matte rubber surround.

Usage:  python make_textures.py  [size]      (default 2048)
Output: ./textures/*.png   (BaseColor = sRGB, everything else = Raw/linear)
"""
import os, sys
import numpy as np
from PIL import Image

N = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

fy = np.fft.fftfreq(N)[:, None]
fx = np.fft.fftfreq(N)[None, :]
fr = np.sqrt(fx * fx + fy * fy)


def band_noise(period_px, width=0.18):
    """Periodic (tileable) noise filtered to a narrow ring -> labyrinth pattern."""
    f0 = 1.0 / period_px
    ring = np.exp(-((fr - f0) ** 2) / (2 * (f0 * width) ** 2))
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * ring))
    return n / n.std()


def low_noise(period_px):
    g = np.exp(-(fr * period_px) ** 2)
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * g))
    n -= n.min()
    return n / n.max()


def blur(img, px):
    g = np.exp(-2 * (np.pi * fr * px) ** 2)
    return np.real(np.fft.ifft2(np.fft.fft2(img) * g))


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    n = np.dstack([-dx, dy, np.ones_like(h)])          # OpenGL (+Y) convention
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n


def save_gray(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 65535).astype(np.uint16)).save(os.path.join(OUT, name))


def save_rgb(a, name, srgb=False):
    a = np.clip(a, 0, 1)
    if srgb:
        a = np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name))


def save_normal(n, name):
    save_rgb(n * 0.5 + 0.5, name)


# ---------------------------------------------------------------- BODY (powder coat)
s = N / 2048.0
maze = band_noise(22 * s)                       # fine labyrinth
lines = 1.0 - smoothstep(0.0, 0.55, np.abs(maze))   # thin raised worm-lines
lines = blur(lines, 0.8 * s)
grain = band_noise(3.5 * s, 0.6) * 0.15         # micro powder grain
macro = low_noise(N / 6)                        # large soft variation
height = np.clip(0.5 + 0.35 * lines + 0.05 * grain + 0.06 * (macro - 0.5), 0, 1)

base_lin = 0.030 + 0.010 * lines + 0.004 * (macro - 0.5) + 0.002 * grain   # linear, very dark charcoal
base = np.dstack([base_lin * 0.98, base_lin * 0.99, base_lin * 1.03])
rough = np.clip(0.60 - 0.07 * lines + 0.05 * (macro - 0.5) + 0.03 * grain, 0, 1)

save_rgb(base, "Body_BaseColor.png", srgb=True)
save_gray(rough, "Body_Roughness.png")
save_gray(height, "Body_Height.png")
save_normal(normal_from_height(height, 6.0 / s), "Body_Normal.png")

# ---------------------------------------------------------------- CONE (woven fibre)
y, x = np.mgrid[0:N, 0:N].astype(np.float32)
cells = 96                                      # weave repeats across the tile
u = x / N * cells * 2 * np.pi
v = y / N * cells * 2 * np.pi
ci = np.floor(u / np.pi).astype(int)
cj = np.floor(v / np.pi).astype(int)
tu = np.abs(np.sin(u))                          # thread profile across a warp strand
tv = np.abs(np.sin(v))                          # thread profile across a weft strand
pu = np.sin(np.mod(v, np.pi))                   # warp strand rises/falls along its length
pv = np.sin(np.mod(u, np.pi))
over = ((ci + cj) % 2 == 0)                     # plain over/under weave
weave = np.where(over, tu ** 0.6 * (0.55 + 0.45 * pu), tv ** 0.6 * (0.55 + 0.45 * pv))
weave = blur(weave, 0.7 * s)
cone_h = np.clip(0.5 + 0.35 * (weave - 0.5) + 0.04 * band_noise(5 * s, 0.6) + 0.05 * (low_noise(N / 4) - 0.5), 0, 1)
cone_base = 0.028 + 0.025 * weave
save_rgb(np.dstack([cone_base, cone_base, cone_base * 1.03]), "Cone_BaseColor.png", srgb=True)
save_gray(np.clip(0.42 - 0.12 * weave + 0.04 * (low_noise(N / 5) - 0.5), 0, 1), "Cone_Roughness.png")
save_gray(cone_h, "Cone_Height.png")
save_normal(normal_from_height(cone_h, 5.0 / s), "Cone_Normal.png")

# ---------------------------------------------------------------- RUBBER surround
rub_h = np.clip(0.5 + 0.08 * band_noise(4 * s, 0.7) + 0.05 * (low_noise(N / 8) - 0.5), 0, 1)
save_rgb(np.full((N, N, 3), 0.022), "Rubber_BaseColor.png", srgb=True)
save_gray(np.clip(0.72 + 0.05 * (rub_h - 0.5), 0, 1), "Rubber_Roughness.png")
save_gray(rub_h, "Rubber_Height.png")
save_normal(normal_from_height(rub_h, 2.0 / s), "Rubber_Normal.png")

print("Wrote maps to", OUT)
