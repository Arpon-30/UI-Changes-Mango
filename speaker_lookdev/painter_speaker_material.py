"""
Substance 3D Painter  -  Speaker material builder
--------------------------------------------------
Builds layers that match the reference speaker (matte charcoal powder-coat with
a fine raised maze emboss, woven cone, matte rubber surround) in the open project.

HOW TO RUN (Painter 8.3+ / 9 / 10):
  1. Generate the maps first:  python make_textures.py   (creates ./textures)
  2. Edit TEXTURE_DIR below so it points at that textures folder.
  3. Painter > Python > (or Window > Views > Python Console) and paste this file,
     or copy it into  Documents/Adobe/Adobe Substance 3D Painter/python/startup/
  4. Change MODE if needed and run.

MODE:
  "auto"   -> every texture set is processed; its name picks the preset
              (cone/woofer/dome/tweeter -> Cone, surround/rubber/ring -> Rubber,
               everything else -> Body)
  "body" / "cone" / "rubber" -> apply that preset to the ACTIVE texture set only
"""
import os
import substance_painter.textureset as ts
import substance_painter.layerstack as ls
import substance_painter.resource as res
import substance_painter.colormanagement as cm
import substance_painter.project as project
import substance_painter.logging as log

# >>>>>>>>>>>>>>>>>>>>  EDIT THIS  <<<<<<<<<<<<<<<<<<<<
TEXTURE_DIR = r"C:/speaker_lookdev/textures"
MODE = "auto"
# Tiling of the maps on the model (raise if the maze looks too big)
TILING = {"Body": 6.0, "Cone": 10.0, "Rubber": 4.0}
# >>>>>>>>>>>>>>>>>>>>>>>>>><<<<<<<<<<<<<<<<<<<<<<<<<<<<

PRESETS = {
    # name : (base color linear RGB, roughness, metallic, height strength)
    "Body":   ((0.030, 0.030, 0.031), 0.60, 0.0, 0.35),
    "Cone":   ((0.032, 0.032, 0.034), 0.40, 0.0, 0.30),
    "Rubber": ((0.022, 0.022, 0.022), 0.72, 0.0, 0.10),
}
CH = ls.ChannelType


def _import(name):
    path = os.path.join(TEXTURE_DIR, name).replace("\\", "/")
    if not os.path.isfile(path):
        log.warning("Missing texture: " + path)
        return None
    r = res.import_project_resource(path, res.Usage.TEXTURE)
    return r.identifier()


def _try(fn, *a):
    try:
        return fn(*a)
    except Exception as e:  # API differs a bit between Painter versions
        log.warning("speaker script: %s(%s) skipped -> %s" % (getattr(fn, "__name__", fn), a[:1], e))


def _set_tiling(layer, tiling):
    try:
        params = layer.get_projection_parameters()
        params.uv_transformation.scale = [tiling, tiling]
        layer.set_projection_parameters(params)
    except Exception:
        try:  # fall back to tri-planar if UV transform isn't available
            layer.set_projection_mode(ls.ProjectionMode.Triplanar)
        except Exception as e:
            log.warning("Could not set tiling: %s" % e)


def build(stack, preset):
    col, rough, metal, hstrength = PRESETS[preset]
    available = set(stack.all_channels().keys())
    pos = ls.InsertPosition.from_textureset_stack(stack)

    # ---- 1. Base fill: flat charcoal colour / roughness / metallic
    base = ls.insert_fill(pos)
    base.set_name("%s_Base" % preset)
    chans = {c for c in (CH.BaseColor, CH.Roughness, CH.Metallic) if c in available}
    base.active_channels = chans
    if CH.BaseColor in chans:
        _try(base.set_source, CH.BaseColor, cm.Color(*col))
    if CH.Roughness in chans:
        _try(base.set_source, CH.Roughness, cm.Color(rough, rough, rough))
    if CH.Metallic in chans:
        _try(base.set_source, CH.Metallic, cm.Color(metal, metal, metal))

    # ---- 2. Detail fill: the maze / weave pattern (colour, roughness, normal)
    pos = ls.InsertPosition.above_node(base)
    det = ls.insert_fill(pos)
    det.set_name("%s_Pattern" % preset)
    maps = {
        CH.BaseColor: _import("%s_BaseColor.png" % preset),
        CH.Roughness: _import("%s_Roughness.png" % preset),
        CH.Normal: _import("%s_Normal.png" % preset),
    }
    if CH.Height in available and preset != "Body":
        maps[CH.Height] = _import("%s_Height.png" % preset)
    maps = {c: m for c, m in maps.items() if m is not None and c in available}
    det.active_channels = set(maps.keys())
    for c, m in maps.items():
        _try(det.set_source, c, m)
    _set_tiling(det, TILING[preset])

    # ---- 3. Subtle edge sheen (powder coat catches light on rounded edges)
    if preset == "Body" and CH.Roughness in available:
        pos = ls.InsertPosition.above_node(det)
        edge = ls.insert_fill(pos)
        edge.set_name("Body_EdgeSheen (paint mask if needed)")
        edge.active_channels = {CH.Roughness}
        _try(edge.set_source, CH.Roughness, cm.Color(0.45, 0.45, 0.45))
        _try(edge.set_opacity, 0.35)
    log.info("speaker script: built '%s' on %s" % (preset, stack))


def preset_for(name):
    n = name.lower()
    if any(k in n for k in ("cone", "woofer", "dome", "tweeter", "driver")):
        return "Cone"
    if any(k in n for k in ("surround", "rubber", "ring", "gasket")):
        return "Rubber"
    return "Body"


def run():
    if not project.is_open():
        log.error("Open your speaker project first.")
        return
    if MODE == "auto":
        for tset in ts.all_texture_sets():
            for stack in tset.all_stacks():
                build(stack, preset_for(tset.name()))
    else:
        build(ts.get_active_stack(), MODE.capitalize())
    log.info("Speaker material done. Export with 'Arnold (AiStandardSurface)' preset.")


run()
