# Speaker Lookdev — Substance Painter + Maya (Arnold)

Reference: matte charcoal powder-coat cabinet with a fine raised **maze/labyrinth emboss**,
a woven-fibre woofer cone and tweeter dome, and a matte rubber surround, shot on a grey seamless backdrop.

## Files
| File | Kaj (what it does) |
|---|---|
| `textures/` | Tileable PBR maps (1K) — `Body_*`, `Cone_*`, `Rubber_*` (BaseColor = sRGB, baki sob Raw) |
| `make_textures.py` | Map gulo abar banay. 2K/4K: `python make_textures.py 2048` (numpy + Pillow lagbe) |
| `painter_speaker_material.py` | Substance Painter e layer banay (base fill + pattern fill + edge sheen) |
| `maya_speaker_arnold.py` | Maya te material, studio, light, camera, animation, Arnold render settings — ek click e |

## Step 1 — Substance Painter
1. `painter_speaker_material.py` khule `TEXTURE_DIR` e `textures` folder er path din.
2. Painter: **Python > Python Console** (ba Window > Views > Python Console) e paste kore run.
   - `MODE = "auto"`: texture set er nam e `cone/woofer/dome/tweeter` thakle Cone, `surround/rubber/ring` thakle Rubber, baki Body.
   - Ek texture set e pura speaker thakle: `MODE = "body"` diye run korun, tarpor cone/surround er jonno
     notun fill layer e **mask** paint korun (ba `MODE="cone"` alada layer banie mask din).
3. Maze beshi boro/choto lagle `TILING` value change korun (UV layout er upor nirbhor kore).
4. **File > Export Textures** → preset **"Arnold (AiStandardSurface)"**, PNG 8/16-bit.

## Step 2 — Maya + Arnold
1. Speaker er **top group** select korun.
2. Script Editor → **Python** tab → `maya_speaker_arnold.py` puro paste → Ctrl+Enter. Ekta window khulbe.
3. **Set root** → (optional) cone/dome select kore **Cone ← selection**, surround select kore **Rubber ← selection**.
4. Folder e texture folder din:
   - Generated maps use korle **Painter set** khali rakhun → tri-planar (UV lagbe na).
   - Painter export use korle **Painter set** e texture-set er nam din (jemon `Speaker_Body` ba `Speaker`).
5. **BUILD** chapun. Script abar chalale ager studio delete hoye notun kore banay (apnar model safe thake).

### Ja ja toiri hoy (all under `SPK_STUDIO_GRP`)
- **Materials**: `aiStandardSurface` — body roughness ~0.6 + sheen (powder-coat), cone low coat, rubber 0.72.
- **Studio**: grey seamless cyclorama (reference photo er moto).
- **Lights**: key softbox (left-high), fill, 2 ta rim strip (black cabinet ke background theke alada kore),
  top light (backdrop gradient), dim skydome, ar ekta **sweep light** — highlight ta cabinet er upor diye slide kore jay.
- **Camera** `SPK_render_CAM`: 85 mm, Arnold DOF, focus automatically speaker e lock.
- **Animation** (240 f, 24 fps, 10 s):
  - Hero 3/4 angle theke ease-in/ease-out 360° turntable, shes e abar hero angle e soft landing.
  - Camera slow push-in + crane down (wide → close).
  - Frame 50–160: light sweep; opening e key light reveal.
- **Arnold**: AA 5 (adaptive, max 10), diffuse/specular 2, motion blur, gaussian 1.5, OIDN denoiser,
  1920×1080, EXR (ba PNG) → `images/<Scene>/speaker_turntable.####.exr`.

Render: **Render > Render Sequence** (Arnold).

## Tweak tips
- Maze pattern boro/choto: `SPK_Body_*_TRI` node er **Scale** (tile size, scene unit e). Kom = choto pattern.
- Emboss depth: `SPK_Body_BUMP.bumpHeight`.
- Aro kalo/matte: `SPK_Body_MTL.specularRoughness` 0.65–0.7.
- Render khub noisy hole: `AASamplesMax` 12–16, ba light gulor `aiSamples` 3.
