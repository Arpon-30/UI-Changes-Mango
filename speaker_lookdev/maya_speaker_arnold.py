"""
Maya + Arnold  -  Speaker product shot / turntable builder
-----------------------------------------------------------
Builds a professional product-commercial setup around your speaker model:

  * aiStandardSurface materials that match the reference (charcoal powder-coat
    with maze emboss, woven cone, matte rubber), using either
      - Substance Painter exports  (UV based), or
      - the generated tileable maps (tri-planar, no UVs needed)
  * Seamless grey cyclorama backdrop (like the reference photo)
  * Soft studio lighting: big key softbox, fill, two rim strips, kicker sweep, dim skydome
  * 85 mm camera with Arnold depth of field, focus locked to the speaker
  * 10 s animation (240 f @ 24 fps): eased 360 turntable, slow camera push-in + crane,
    and a light sweep that slides a highlight across the cabinet
  * Arnold render settings (adaptive sampling, motion blur, denoiser, EXR/PNG output)

HOW TO RUN
  1. Generate textures once:  python make_textures.py      (or export from Painter)
  2. In Maya: select the TOP group of your speaker model.
  3. Script Editor > Python tab > paste this whole file > run (Ctrl+Enter).
     A small window opens: set the texture folder, choose the parts, press BUILD.

Works in Maya 2022-2026 with MtoA 5.x.  Everything goes into the namespace-free
group  SPK_STUDIO_GRP  so you can delete it and run again at any time.
"""
import os
import maya.cmds as cmds
import maya.mel as mel

# --------------------------------------------------------------------------- config
FPS = "film"            # 24 fps
START, END = 1, 240
RES = (1920, 1080)
DEFAULT_TEX_DIR = (os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
                   if "__file__" in globals() else "C:/speaker_lookdev/textures")

# Substance Painter "Arnold (AiStandardSurface)" export suffixes
SP_SUFFIX = {
    "base": ["BaseColor", "Base_Color", "baseColor", "Albedo", "Diffuse"],
    "rough": ["Roughness", "specularRoughness", "Rough"],
    "metal": ["Metalness", "Metallic", "metalness"],
    "normal": ["Normal", "Normal_OpenGL", "normal"],
    "height": ["Height", "Displacement"],
}

LOOKS = {
    # look: base colour (lin), roughness, coat, tiling, bump/normal strength
    "Body":   dict(color=(0.030, 0.030, 0.031), rough=0.60, coat=0.0, tiling=2.5, bump=1.0),
    "Cone":   dict(color=(0.032, 0.032, 0.034), rough=0.40, coat=0.15, tiling=1.5, bump=0.8),
    "Rubber": dict(color=(0.022, 0.022, 0.022), rough=0.72, coat=0.0, tiling=2.0, bump=0.3),
}


# --------------------------------------------------------------------------- utils
def _ensure_arnold():
    if not cmds.pluginInfo("mtoa", q=True, loaded=True):
        cmds.loadPlugin("mtoa")
    cmds.setAttr("defaultRenderGlobals.currentRenderer", "arnold", type="string")
    try:  # make sure defaultArnoldRenderOptions etc. exist
        import mtoa.core as core
        core.createOptions()
    except Exception:
        pass


def _set(attr, value, typ=None):
    """setAttr that never stops the script (attr names drift between MtoA versions)."""
    try:
        if not cmds.objExists(attr):
            return False
        if typ:
            cmds.setAttr(attr, value, type=typ)
        elif isinstance(value, (list, tuple)):
            cmds.setAttr(attr, *value, type="double3")
        else:
            cmds.setAttr(attr, value)
        return True
    except Exception as e:
        cmds.warning("skip %s: %s" % (attr, e))
        return False


def _find_map(folder, prefix, key):
    if not folder or not os.path.isdir(folder):
        return None
    files = os.listdir(folder)
    for suf in SP_SUFFIX[key]:
        for f in files:
            stem, ext = os.path.splitext(f)
            if ext.lower() not in (".png", ".exr", ".tif", ".tiff", ".tx", ".jpg"):
                continue
            if stem.lower().startswith(prefix.lower()) and stem.lower().endswith(suf.lower()):
                return os.path.join(folder, f).replace("\\", "/")
    return None


def _file_node(path, name, raw=True, place=None):
    f = cmds.shadingNode("file", asTexture=True, isColorManaged=True, name=name)
    cmds.setAttr(f + ".fileTextureName", path, type="string")
    _set(f + ".colorSpace", "Raw" if raw else "sRGB", "string")
    _set(f + ".ignoreColorSpaceFileRules", 1)
    if raw:
        _set(f + ".alphaIsLuminance", 1)
    if place:
        for a in ("coverage", "translateFrame", "rotateFrame", "mirrorU", "mirrorV", "stagger",
                  "wrapU", "wrapV", "repeatUV", "offset", "rotateUV", "noiseUV",
                  "vertexUvOne", "vertexUvTwo", "vertexUvThree", "vertexCameraOne"):
            cmds.connectAttr(place + "." + a, f + "." + a, f=True)
        cmds.connectAttr(place + ".outUV", f + ".uvCoord", f=True)
        cmds.connectAttr(place + ".outUvFilterSize", f + ".uvFilterSize", f=True)
    return f


def _triplanar(src_attr, name, scale):
    """scale = size of one texture tile in scene units (tweak on the node if needed)."""
    t = cmds.shadingNode("aiTriplanar", asUtility=True, name=name)
    cmds.connectAttr(src_attr, t + ".input", f=True)
    _set(t + ".scale", (scale, scale, scale))
    _set(t + ".blend", 0.25)
    _set(t + ".coordSpace", 1)        # 1 = object space -> pattern sticks to the turning speaker
    return t


# --------------------------------------------------------------------------- materials
def build_material(look, tex_dir, sp_prefix=None, size=20.0):
    """Returns shading group. sp_prefix -> use Painter exports (UV), else tri-planar maps."""
    cfg = LOOKS[look]
    mtl = cmds.shadingNode("aiStandardSurface", asShader=True, name="SPK_%s_MTL" % look)
    sg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name="SPK_%s_SG" % look)
    cmds.connectAttr(mtl + ".outColor", sg + ".surfaceShader", f=True)

    _set(mtl + ".base", 1.0)
    _set(mtl + ".baseColor", cfg["color"])
    _set(mtl + ".specular", 0.5)
    _set(mtl + ".specularIOR", 1.5)
    _set(mtl + ".specularRoughness", cfg["rough"])
    _set(mtl + ".metalness", 0.0)
    _set(mtl + ".coat", cfg["coat"])
    _set(mtl + ".coatRoughness", 0.35)
    _set(mtl + ".sheen", 0.08 if look == "Body" else 0.0)   # soft powder-coat falloff
    _set(mtl + ".sheenRoughness", 0.5)

    use_sp = bool(sp_prefix) and _find_map(tex_dir, sp_prefix, "base")
    if use_sp:
        # ---------------- Substance Painter exports (needs UVs)
        place = cmds.shadingNode("place2dTexture", asUtility=True, name="SPK_%s_place2d" % look)
        b = _find_map(tex_dir, sp_prefix, "base")
        r = _find_map(tex_dir, sp_prefix, "rough")
        m = _find_map(tex_dir, sp_prefix, "metal")
        n = _find_map(tex_dir, sp_prefix, "normal")
        fb = _file_node(b, "SPK_%s_base_FILE" % look, raw=False, place=place)
        cmds.connectAttr(fb + ".outColor", mtl + ".baseColor", f=True)
        if r:
            fr = _file_node(r, "SPK_%s_rough_FILE" % look, place=place)
            cmds.connectAttr(fr + ".outAlpha", mtl + ".specularRoughness", f=True)
        if m:
            fm = _file_node(m, "SPK_%s_metal_FILE" % look, place=place)
            cmds.connectAttr(fm + ".outAlpha", mtl + ".metalness", f=True)
        if n:
            fn = _file_node(n, "SPK_%s_normal_FILE" % look, place=place)
            nm = cmds.shadingNode("aiNormalMap", asUtility=True, name="SPK_%s_NRM" % look)
            cmds.connectAttr(fn + ".outColor", nm + ".input", f=True)
            _set(nm + ".strength", 1.0)
            cmds.connectAttr(nm + ".outValue", mtl + ".normalCamera", f=True)
        print("[speaker] %s <- Substance Painter maps (%s*)" % (look, sp_prefix))
    else:
        # ---------------- generated tileable maps, tri-planar (no UVs needed)
        tiles = size / cfg["tiling"]       # tile size in scene units
        b = os.path.join(tex_dir, "%s_BaseColor.png" % look).replace("\\", "/")
        r = os.path.join(tex_dir, "%s_Roughness.png" % look).replace("\\", "/")
        h = os.path.join(tex_dir, "%s_Height.png" % look).replace("\\", "/")
        if os.path.isfile(b):
            fb = _file_node(b, "SPK_%s_base_FILE" % look, raw=False)
            tb = _triplanar(fb + ".outColor", "SPK_%s_base_TRI" % look, tiles)
            cmds.connectAttr(tb + ".outColor", mtl + ".baseColor", f=True)
        if os.path.isfile(r):
            fr = _file_node(r, "SPK_%s_rough_FILE" % look)
            tr = _triplanar(fr + ".outColor", "SPK_%s_rough_TRI" % look, tiles)
            cmds.connectAttr(tr + ".outColorR", mtl + ".specularRoughness", f=True)
        if os.path.isfile(h):
            fh = _file_node(h, "SPK_%s_height_FILE" % look)
            th = _triplanar(fh + ".outColor", "SPK_%s_height_TRI" % look, tiles)
            bump = cmds.shadingNode("aiBump2d", asUtility=True, name="SPK_%s_BUMP" % look)
            cmds.connectAttr(th + ".outColorR", bump + ".bumpMap", f=True)
            _set(bump + ".bumpHeight", size * 0.003 * cfg["bump"])
            cmds.connectAttr(bump + ".outValue", mtl + ".normalCamera", f=True)
        if not os.path.isfile(b):
            cmds.warning("[speaker] textures not found in %s - using flat colour for %s" % (tex_dir, look))
        else:
            print("[speaker] %s <- generated tri-planar maps" % look)
    return sg


def assign(sg, objects):
    if objects:
        cmds.sets(objects, e=True, forceElement=sg)


# --------------------------------------------------------------------------- scene
def _bbox(root):
    bb = cmds.exactWorldBoundingBox(root)
    c = ((bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, (bb[2] + bb[5]) / 2)
    size = max(bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2])
    return bb, c, size


def build_cyclorama(parent, floor_y, size):
    """Seamless curved backdrop, mid grey like the reference."""
    import math
    S = size
    W, front, back, R_, H = S * 14.0, S * 6.0, S * 2.4, S * 1.4, S * 7.0
    arc = 0.5 * math.pi * R_
    L = (front + back) + arc + H                      # floor + curve + wall
    rows = 120
    cyc = cmds.polyPlane(w=W, h=L, sx=1, sy=rows, ch=False, name="SPK_cyclorama_GEO")[0]

    def profile(d):                                    # d = distance from front edge
        if d <= front + back:
            return floor_y, front - d
        d -= front + back
        if d <= arc:
            a = d / R_
            return floor_y + R_ - R_ * math.cos(a), -back - R_ * math.sin(a)
        return floor_y + R_ + (d - arc), -back - R_

    n = cmds.polyEvaluate(cyc, v=True)
    for i in range(n):
        x, _, z = cmds.pointPosition("%s.vtx[%d]" % (cyc, i), w=True)
        y2, z2 = profile(L / 2.0 - z)                  # +z edge of the plane = front (keeps normals up)
        cmds.xform("%s.vtx[%d]" % (cyc, i), ws=True, t=(x, y2, z2))
    cmds.polySoftEdge(cyc, a=180, ch=False)
    cmds.parent(cyc, parent)

    mtl = cmds.shadingNode("aiStandardSurface", asShader=True, name="SPK_cyc_MTL")
    sg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name="SPK_cyc_SG")
    cmds.connectAttr(mtl + ".outColor", sg + ".surfaceShader", f=True)
    _set(mtl + ".baseColor", (0.16, 0.17, 0.18))
    _set(mtl + ".specularRoughness", 0.75)
    _set(mtl + ".specular", 0.25)
    cmds.sets(cyc, e=True, forceElement=sg)
    return cyc


def _light(kind, name):
    try:
        import mtoa.utils as mu
        shape, xform = mu.createLocator(kind, asLight=True)
        xform = cmds.rename(xform, name)
    except Exception:
        shape = cmds.shadingNode(kind, asLight=True)
        xform = cmds.rename(cmds.listRelatives(shape, p=True)[0], name)
    shape = cmds.listRelatives(xform, s=True, f=True)[0]
    return xform, shape


def _aim(xform, target_pos):
    tmp = cmds.spaceLocator()[0]
    cmds.xform(tmp, ws=True, t=target_pos)
    cmds.delete(cmds.aimConstraint(tmp, xform, aimVector=(0, 0, -1), upVector=(0, 1, 0), worldUpType="scene"))
    cmds.delete(tmp)


def build_lights(parent, center, size, floor_y):
    S = size
    cx, cy, cz = center
    lights = {}

    def area(name, pos, scale, exposure, color=(1, 1, 1), spread=1.0):
        x, s = _light("aiAreaLight", name)
        cmds.xform(x, ws=True, t=pos)
        cmds.setAttr(x + ".scale", scale[0] / 2.0, scale[1] / 2.0, 1)   # quad is 2x2 units
        _aim(x, center)
        _set(s + ".exposure", exposure)
        _set(s + ".intensity", 1.0)
        _set(s + ".color", color)
        _set(s + ".aiSpread", spread)
        _set(s + ".aiSamples", 2)
        _set(s + ".aiNormalize", 0)      # radiance independent of scene scale
        cmds.parent(x, parent)
        lights[name] = (x, s)
        return x, s

    # Key: big soft box, camera-left, high   (soft gradient on the front baffle like the photo)
    area("SPK_key_LGT", (cx - S * 2.2, cy + S * 1.8, cz + S * 1.6), (S * 1.6, S * 1.6, 1), 3.5, (1.0, 0.98, 0.95), 0.9)
    # Fill: large, very soft, camera-right
    area("SPK_fill_LGT", (cx + S * 2.6, cy + S * 0.4, cz + S * 1.8), (S * 2.0, S * 2.0, 1), 1.3, (0.95, 0.97, 1.0), 1.0)
    # Two rim strips behind - separate the black cabinet from the grey backdrop
    area("SPK_rimL_LGT", (cx - S * 1.6, cy + S * 0.6, cz - S * 1.8), (S * 0.25, S * 1.8, 1), 5.3, (0.9, 0.95, 1.0), 0.6)
    area("SPK_rimR_LGT", (cx + S * 1.6, cy + S * 0.6, cz - S * 1.8), (S * 0.25, S * 1.8, 1), 5.3, (0.9, 0.95, 1.0), 0.6)
    # Top light for the backdrop gradient
    area("SPK_top_LGT", (cx, cy + S * 3.0, cz - S * 1.0), (S * 3.0, S * 3.0, 1), 1.2, (1, 1, 1), 1.0)
    # Kicker: thin strip that sweeps across (animated) -> moving highlight on the cabinet
    kx, ks = area("SPK_sweep_LGT", (cx - S * 2.5, cy + S * 0.5, cz + S * 1.4), (S * 0.12, S * 2.2, 1), 6.0, (1, 1, 1), 0.3)

    # dim skydome for ambient lift in the blacks
    sx, ss = _light("aiSkyDomeLight", "SPK_dome_LGT")
    _set(ss + ".intensity", 0.15)
    _set(ss + ".color", (0.85, 0.88, 0.92))
    _set(ss + ".camera", 0)          # dome invisible to camera
    _set(ss + ".aiSamples", 2)
    cmds.parent(sx, parent)
    lights["SPK_dome_LGT"] = (sx, ss)
    return lights


def build_camera(parent, center, size):
    cam, shape = cmds.camera(name="SPK_render_CAM")
    cam = cmds.rename(cam, "SPK_render_CAM")
    shape = cmds.listRelatives(cam, s=True, f=True)[0]
    cmds.setAttr(shape + ".focalLength", 85)
    cmds.setAttr(shape + ".nearClipPlane", size * 0.01)
    cmds.setAttr(shape + ".farClipPlane", size * 200)
    _set(shape + ".renderable", 1)
    for c in cmds.ls(type="camera"):
        if c != cmds.ls(shape)[0] and cmds.getAttr(c + ".renderable"):
            cmds.setAttr(c + ".renderable", 0)

    # aim rig: camera looks at a locator that sits at the speaker's centre
    aim = cmds.spaceLocator(name="SPK_cam_AIM")[0]
    cmds.xform(aim, ws=True, t=(center[0], center[1] - size * 0.03, center[2]))
    cmds.aimConstraint(aim, cam, aimVector=(0, 0, -1), upVector=(0, 1, 0), worldUpType="scene")
    cmds.parent(cam, parent)
    cmds.parent(aim, parent)

    # Arnold DOF - focus distance follows the aim locator automatically
    _set(shape + ".aiEnableDOF", 1)
    _set(shape + ".aiApertureSize", size * 0.006)
    _set(shape + ".aiApertureBlades", 7)
    _set(shape + ".aiApertureRotation", 12)
    dist = cmds.shadingNode("distanceBetween", asUtility=True, name="SPK_focus_DIST")
    cmds.connectAttr(cam + ".worldMatrix[0]", dist + ".inMatrix1", f=True)
    cmds.connectAttr(aim + ".worldMatrix[0]", dist + ".inMatrix2", f=True)
    cmds.connectAttr(dist + ".distance", shape + ".aiFocusDistance", f=True)
    return cam, shape, aim


# --------------------------------------------------------------------------- animation
def _key(node, attr, frame, value, tan="spline"):
    cmds.setKeyframe(node, attribute=attr, t=frame, v=value, inTangentType=tan, outTangentType=tan)


def _ease(node, attrs):
    """Flat tangents on first/last key = smooth ease-in / ease-out (commercial feel)."""
    for a in attrs:
        keys = cmds.keyframe(node, at=a, q=True, tc=True) or []
        if keys:
            cmds.keyTangent(node, at=a, t=(keys[0], keys[0]), itt="flat", ott="flat")
            cmds.keyTangent(node, at=a, t=(keys[-1], keys[-1]), itt="flat", ott="flat")


def build_animation(turn_grp, cam, aim, lights, center, size):
    S = size
    cx, cy, cz = center
    cmds.currentUnit(time=FPS)
    cmds.playbackOptions(min=START, max=END, ast=START, aet=END)

    # 1) Speaker: hero 3/4 angle -> full eased 360 -> settles back on the hero angle
    hero = -32.0
    _key(turn_grp, "rotateY", START, hero, "flat")
    _key(turn_grp, "rotateY", 24, hero + 4, "spline")            # slow start
    _key(turn_grp, "rotateY", 200, hero + 352, "spline")
    _key(turn_grp, "rotateY", END, hero + 360, "flat")             # soft landing + hold

    # 2) Camera: slow push-in + crane down (wide establishing -> intimate close)
    dist0, dist1 = S * 4.6, S * 3.1
    _key(cam, "translateX", START, cx + S * 0.35, "flat")
    _key(cam, "translateX", END, cx - S * 0.25, "flat")
    _key(cam, "translateY", START, cy + S * 0.75, "flat")
    _key(cam, "translateY", END, cy + S * 0.18, "flat")
    _key(cam, "translateZ", START, cz + dist0, "flat")
    _key(cam, "translateZ", END, cz + dist1, "flat")
    _ease(cam, ["translateX", "translateY", "translateZ"])
    # aim drifts slightly toward the woofer at the end
    _key(aim, "translateY", START, cy, "flat")
    _key(aim, "translateY", END, cy - S * 0.08, "flat")

    # 3) Light sweep: kicker slides across -> highlight glides over cabinet edge
    kx, ks = lights["SPK_sweep_LGT"]
    _key(kx, "translateX", 60, cx - S * 2.5, "flat")
    _key(kx, "translateX", 150, cx + S * 2.5, "flat")
    _key(ks, "intensity", 50, 0.0, "flat")
    _key(ks, "intensity", 75, 1.0, "spline")
    _key(ks, "intensity", 135, 1.0, "spline")
    _key(ks, "intensity", 160, 0.0, "flat")

    # 4) Opening/closing: key light gently rises in, like a reveal
    k = lights["SPK_key_LGT"][1]
    _key(k, "exposure", START, 2.6, "flat")
    _key(k, "exposure", 36, 3.5, "flat")

    cmds.currentTime(START)


# --------------------------------------------------------------------------- render settings
def render_settings(cam_shape, out_name="speaker_turntable", exr=True):
    ro = "defaultArnoldRenderOptions"
    # sampling (good quality / speed balance for a black matte product)
    _set(ro + ".AASamples", 5)
    _set(ro + ".GIDiffuseSamples", 2)
    _set(ro + ".GISpecularSamples", 2)
    _set(ro + ".GITransmissionSamples", 1)
    _set(ro + ".GISssSamples", 1)
    _set(ro + ".GIDiffuseDepth", 2)
    _set(ro + ".GISpecularDepth", 2)
    _set(ro + ".enableAdaptiveSampling", 1)
    _set(ro + ".AASamplesMax", 10)
    _set(ro + ".AAAdaptiveThreshold", 0.015)
    _set(ro + ".lightSamples", 0)
    # motion blur (camera + rotation)
    _set(ro + ".motion_blur_enable", 1)
    _set(ro + ".mb_en", 1)
    _set(ro + ".motion_frames", 0.5)
    _set(ro + ".range_type", 0)         # centred on frame
    # filter
    _set("defaultArnoldFilter.aiTranslator", "gaussian", "string")
    _set("defaultArnoldFilter.width", 1.5)

    # output
    rg = "defaultRenderGlobals"
    _set(rg + ".animation", 1)
    _set(rg + ".outFormatControl", 0)
    _set(rg + ".putFrameBeforeExt", 1)
    _set(rg + ".extensionPadding", 4)
    _set(rg + ".periodInExt", 1)
    _set(rg + ".startFrame", START)
    _set(rg + ".endFrame", END)
    _set(rg + ".imageFilePrefix", "<Scene>/" + out_name, "string")
    _set("defaultResolution.width", RES[0])
    _set("defaultResolution.height", RES[1])
    _set("defaultResolution.deviceAspectRatio", float(RES[0]) / RES[1])
    _set("defaultResolution.pixelAspect", 1.0)
    _set("defaultArnoldDriver.aiTranslator", "exr" if exr else "png", "string")
    _set("defaultArnoldDriver.halfPrecision", 1)
    _set("defaultArnoldDriver.exrCompression", 3)  # zip

    # Denoiser (OIDN imager, MtoA 5+) - noise-free blacks at low sample counts
    try:
        if not cmds.ls(type="aiImagerDenoiserOidn"):
            den = cmds.createNode("aiImagerDenoiserOidn", name="SPK_denoise_IMG")
            idx = len(cmds.getAttr("defaultArnoldDriver.imagers", mi=True) or [])
            cmds.connectAttr(den + ".message", "defaultArnoldDriver.imagers[%d]" % idx, f=True)
    except Exception as e:
        cmds.warning("Denoiser imager not added (%s) - enable OIDN in Render Settings > Imagers." % e)

    try:
        mel.eval('lookThroughModelPanel %s modelPanel4;' % cmds.listRelatives(cam_shape, p=True)[0])
    except Exception:
        pass


# --------------------------------------------------------------------------- main build
def build(root=None, tex_dir=DEFAULT_TEX_DIR, parts=None, sp_prefixes=None, exr=True):
    """
    root        : top group of your speaker (default: current selection)
    tex_dir     : folder with generated maps or Painter exports
    parts       : {"Body": [objs], "Cone": [objs], "Rubber": [objs]}  (default: all -> Body)
    sp_prefixes : {"Body": "Speaker_Body", ...}  Painter texture-set names (optional)
    """
    _ensure_arnold()
    if root is None:
        sel = cmds.ls(sl=True, long=True, type="transform")
        if not sel:
            cmds.error("Select the top group of your speaker model first.")
        root = sel[0]
    if cmds.objExists("SPK_STUDIO_GRP"):
        # move YOUR model back out of the turntable before deleting the old studio
        if cmds.objExists("SPK_turntable_GRP"):
            for ch in cmds.listRelatives("SPK_turntable_GRP", c=True, f=True, type="transform") or []:
                cmds.parent(ch, world=True)
            root = cmds.ls(root.split("|")[-1], long=True)[0] if root else root
        cmds.delete("SPK_STUDIO_GRP")
        for n in cmds.ls("SPK_*_MTL", "SPK_*_SG", "SPK_*_FILE", "SPK_*_TRI", "SPK_*_BUMP",
                         "SPK_*_NRM", "SPK_*_place2d", "SPK_focus_DIST", "SPK_denoise_IMG"):
            if cmds.objExists(n):
                cmds.delete(n)

    studio = cmds.group(em=True, name="SPK_STUDIO_GRP")
    bb, center, size = _bbox(root)
    floor_y = bb[1]

    # materials (assigned BEFORE re-parenting so the selected part paths stay valid)
    parts = parts or {"Body": [root]}
    sp_prefixes = sp_prefixes or {}
    for look in ("Body", "Rubber", "Cone"):          # Body first, details override it
        objs = [o for o in (parts.get(look) or []) if cmds.objExists(o)]
        if not objs:
            continue
        sg = build_material(look, tex_dir, sp_prefixes.get(look), size)
        assign(sg, objs)

    # turntable pivot under the speaker
    turn = cmds.group(em=True, name="SPK_turntable_GRP", parent=studio)
    cmds.xform(turn, ws=True, t=(center[0], floor_y, center[2]))
    root = cmds.parent(root, turn)[0]

    build_cyclorama(studio, floor_y, size)
    lights = build_lights(studio, center, size, floor_y)
    cam, cam_shape, aim = build_camera(studio, center, size)
    build_animation(turn, cam, aim, lights, center, size)
    render_settings(cam_shape, exr=exr)
    cmds.select(cl=True)
    print("\n[speaker] DONE.  Render > Render Sequence (Arnold).  Camera: SPK_render_CAM, frames %d-%d\n" % (START, END))


# --------------------------------------------------------------------------- small UI
class _UI(object):
    WIN = "SPK_lookdev_WIN"

    def __init__(self):
        if cmds.window(self.WIN, exists=True):
            cmds.deleteUI(self.WIN)
        self.parts = {"Body": [], "Cone": [], "Rubber": []}
        self.root = None
        cmds.window(self.WIN, title="Speaker Lookdev - Arnold", widthHeight=(430, 330))
        cmds.columnLayout(adj=True, rs=6, co=("both", 8))
        cmds.text(label="1) Select the speaker TOP group, press 'Set root'", al="left")
        self.root_tf = cmds.textFieldButtonGrp(label="Root", bl="Set root", cw3=(60, 270, 80),
                                               bc=lambda *a: self._set_root())
        cmds.text(label="2) Select parts and press the matching button (optional)", al="left")
        cmds.rowLayout(nc=3)
        for look in ("Body", "Cone", "Rubber"):
            cmds.button(label="%s  <- selection" % look, w=135, c=lambda _x, l=look: self._grab(l))
        cmds.setParent("..")
        self.info = cmds.text(label="Body: all  |  Cone: -  |  Rubber: -", al="left")
        cmds.text(label="3) Texture folder (generated maps or Painter export)", al="left")
        self.tex_tf = cmds.textFieldButtonGrp(label="Folder", text=DEFAULT_TEX_DIR, bl="...",
                                              cw3=(60, 300, 50), bc=lambda *a: self._browse())
        self.sp_tf = cmds.textFieldGrp(label="Painter set", text="",
                                       ann="Painter texture-set name prefix, e.g. Speaker_Body. Leave empty for generated maps.",
                                       cw2=(80, 300))
        self.exr_cb = cmds.checkBox(label="EXR output (uncheck for PNG)", v=True)
        cmds.button(label="BUILD  (materials + studio + animation + Arnold)", h=40, bgc=(0.25, 0.45, 0.3),
                    c=lambda *a: self._go())
        cmds.showWindow(self.WIN)

    def _set_root(self):
        sel = cmds.ls(sl=True, long=True, type="transform")
        if sel:
            self.root = sel[0]
            cmds.textFieldButtonGrp(self.root_tf, e=True, text=sel[0].split("|")[-1])

    def _grab(self, look):
        self.parts[look] = cmds.ls(sl=True, long=True) or []
        cmds.text(self.info, e=True, label="  |  ".join(
            "%s: %s" % (k, len(v) if v else ("all" if k == "Body" else "-")) for k, v in self.parts.items()))

    def _browse(self):
        d = cmds.fileDialog2(fm=3, okc="Use folder")
        if d:
            cmds.textFieldButtonGrp(self.tex_tf, e=True, text=d[0])

    def _go(self):
        tex = cmds.textFieldButtonGrp(self.tex_tf, q=True, text=True)
        sp = cmds.textFieldGrp(self.sp_tf, q=True, text=True).strip()
        parts = {k: v for k, v in self.parts.items() if v}
        root = self.root or (cmds.ls(sl=True, long=True, type="transform") or [None])[0]
        if not root:
            cmds.error("Set the speaker root first.")
        parts.setdefault("Body", [root])
        prefixes = {}
        if sp:   # e.g. "Speaker" -> Speaker_Body_*, Speaker_Cone_*, Speaker_Rubber_*  or a single set
            for look in parts:
                prefixes[look] = sp if _find_map(tex, sp, "base") else "%s_%s" % (sp, look)
        build(root, tex, parts, prefixes, cmds.checkBox(self.exr_cb, q=True, v=True))


_UI()
