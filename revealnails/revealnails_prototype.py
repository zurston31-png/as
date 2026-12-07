"""
RevealNails - five-layer press-on nail system: parametric Blender prototype.

Run either way:
    blender -b -P revealnails_prototype.py -- --out ./output [--no-render] [--samples 96]
    python3 revealnails_prototype.py --out ./output        (with the `bpy` pip module)

Builds:
    Scene "RevealNails_Stacked"   - five shells nested at true scale (as worn)
    Scene "RevealNails_Exploded"  - same shells separated along Z with the adhesive interfaces
    Each scene: Cam_Perspective, Cam_Top, Cam_Side, product lighting, labels.

STATUS OF THIS MODEL (read before using any number from it):
    * Shell geometry and thicknesses are DESIGN PLACEHOLDERS chosen for visualization.
    * The four controlled-release adhesive interfaces are VISUAL CONCEPT REPRESENTATIONS.
      Their patterns, chemistry, thickness and peel forces are NOT validated.
    * Only the base layer's conventional press-on nail glue is an existing, known method.
"""

import math
import os
import sys

import bpy  # must come before bmesh when run as the pip bpy module
import bmesh
import numpy as np

# =============================================================================
# 1. EDITABLE DIMENSIONS (millimetres). Change these and re-run.
# =============================================================================
DIM = {
    "nail_length": 16.0,          # cuticle edge to tip, along the nail
    "max_width": 12.0,            # widest point of the shell
    "cuticle_width": 10.0,        # width at the cuticle edge (tapered sides)
    "widest_at": 0.45,            # fraction of length where the sides are widest
    "tip_start": 0.62,            # fraction of length where the rounded tip begins
    "cuticle_round": 1.2,         # how far the cuticle edge bows toward the finger
    "c_curve_radius": 8.0,        # transverse (side-to-side) curvature radius
    "long_apex": 0.35,            # fraction of length at the highest point of the arch
    "long_drop_tip": 0.7,         # how far the tip drops below the arch apex
    "shell_thickness": 0.20,      # each RevealNails shell (a conventional press-on is ~0.5-1.0)
    "interface_thickness": 0.03,  # each controlled-release adhesive layer (PLACEHOLDER)
    "base_glue_thickness": 0.05,  # conventional nail glue under shell 1
    "interface_edge_inset": 0.4,  # adhesive stops this far short of the shell edge
    "explode_gap": 6.0,           # vertical spacing between shells in the exploded scene
}

GRID_SHELL = (48, 72)       # (across, along) mesh resolution for each shell
GRID_ADHESIVE = (110, 150)  # finer grid so the adhesive patterns read clearly
TEXTURE_PX = 1024
MM = 0.001                  # Blender units are metres; all DIM values are mm

# Collection artwork, ordered bottom (shell 1, glued to the natural nail) to top (shell 5, worn first).
SHELLS = [
    {"name": "Shell_1_Base_BareBlush",      "title": "Shell 1 - Base - Bare Blush",     "rgb": (0.91, 0.71, 0.72), "art": "bare_blush"},
    {"name": "Shell_2_PetalFrench",         "title": "Shell 2 - Petal French",          "rgb": (0.96, 0.82, 0.85), "art": "petal_french"},
    {"name": "Shell_3_RosePolka",           "title": "Shell 3 - Rose Polka",            "rgb": (0.91, 0.53, 0.61), "art": "rose_polka"},
    {"name": "Shell_4_BerryOmbre",          "title": "Shell 4 - Berry Ombre",           "rgb": (0.80, 0.33, 0.50), "art": "berry_ombre"},
    {"name": "Shell_5_Top_FuchsiaHeart",    "title": "Shell 5 - Top (worn first) - Fuchsia Heart", "rgb": (0.88, 0.27, 0.48), "art": "fuchsia_heart"},
]

# Interface k sits between shell k and shell k+1. Release order must be top first, so the
# intended peel strength rises toward the bottom - that ordering is a REQUIREMENT, not a result.
INTERFACES = [
    {"name": "Interface_A_Shell1-2_FullFilm",  "title": "Interface A (1-2): full film - CONCEPT, unvalidated",       "rgb": (0.10, 0.75, 0.80), "pattern": "film"},
    {"name": "Interface_B_Shell2-3_Perimeter", "title": "Interface B (2-3): perimeter band - CONCEPT, unvalidated",  "rgb": (0.45, 0.85, 0.20), "pattern": "ring"},
    {"name": "Interface_C_Shell3-4_DotMatrix", "title": "Interface C (3-4): dot matrix - CONCEPT, unvalidated",      "rgb": (1.00, 0.65, 0.10), "pattern": "dots"},
    {"name": "Interface_D_Shell4-5_Stripes",   "title": "Interface D (4-5): release stripes - CONCEPT, unvalidated", "rgb": (0.50, 0.30, 0.95), "pattern": "stripes"},
]
SPEC_STATUS = "VISUAL REPRESENTATION ONLY - NOT A VALIDATED ENGINEERING SPECIFICATION"
DISCLAIMER = ("VISUALIZATION ONLY. Adhesive interface patterns, chemistry, thickness and release\n"
              "forces are unvalidated concepts. All dimensions are editable design placeholders.")


# =============================================================================
# 2. NAIL SURFACE MATHS (pure functions, mm)
# =============================================================================
def half_width(v):
    """Half-width of the outline at length fraction v: tapered sides, then an elliptical rounded tip."""
    d = DIM
    v = np.asarray(v, dtype=float)
    hc, hm, va, vt = d["cuticle_width"] / 2, d["max_width"] / 2, d["widest_at"], d["tip_start"]
    sides = np.where(v < va, hc + (hm - hc) * np.sin(0.5 * np.pi * np.clip(v / va, 0, 1)), hm)
    at_vt = hm  # width where the tip starts (sides stay at max until the tip)
    t = np.clip((v - vt) / (1 - vt), 0, 1)
    tip = at_vt * np.sqrt(np.clip(1 - t * t, 0, 1))
    return np.where(v <= vt, sides, tip)


def height(x, y):
    """Top-of-natural-nail height field z(x, y): transverse C-curve plus a longitudinal arch."""
    d = DIM
    r = d["c_curve_radius"]
    z = np.sqrt(np.clip(r * r - x * x, 1e-6, None)) - r
    apex = d["long_apex"] * d["nail_length"]
    k = d["long_drop_tip"] / (d["nail_length"] - apex) ** 2
    return z - k * (y - apex) ** 2


def height_normal(x, y, e=1e-4):
    """Unit surface normal of the height field (numeric gradient). Robust at the tip point."""
    dzdx = (height(x + e, y) - height(x - e, y)) / (2 * e)
    dzdy = (height(x, y + e) - height(x, y - e)) / (2 * e)
    n = np.stack([-dzdx, -dzdy, np.ones_like(dzdx)], axis=-1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def layer_point(x, y, offset):
    """Point on a layer at nail-space (x, y), pushed `offset` mm along the surface normal."""
    x, y = np.array(float(x)), np.array(float(y))
    return np.array([x, y, height(x, y)]) + height_normal(x, y) * offset


def base_grid(nu, nv):
    """Grid of (u, v) -> base surface points P and normals N. u in [-1, 1], v in [0, 1]."""
    d = DIM
    u = np.linspace(-1, 1, nu)
    v = np.sin(0.5 * np.pi * np.linspace(0, 1, nv)) ** 0.7  # denser rows toward the tip
    U, V = np.meshgrid(u, v)  # shape (nv, nu)
    hw = half_width(V)
    x = U * hw
    y = V * d["nail_length"] - d["cuticle_round"] * (1 - U * U) * (1 - V)
    P = np.stack([x, y, height(x, y)], axis=-1)
    return U, V, hw, P, height_normal(x, y)


def layer_offsets():
    """Normal offsets (inner, outer) of each shell and each adhesive interface above the natural nail."""
    d = DIM
    t, a, g = d["shell_thickness"], d["interface_thickness"], d["base_glue_thickness"]
    shells = [(g + i * (t + a), g + i * (t + a) + t) for i in range(5)]
    interfaces = [(shells[i][1], shells[i + 1][0]) for i in range(4)]
    return shells, interfaces, (0.0, g)


# =============================================================================
# 3. MESH BUILDERS
# =============================================================================
def uv_of(x, y):
    """Planar UV in nail space so artwork is undistorted (shared by all layers)."""
    x0, x1, y0, y1 = art_domain()
    return ((x - x0) / (x1 - x0), (y - y0) / (y1 - y0))


def art_domain(pad=1.5):
    """Nail-space rectangle (mm) the artwork image covers, padded past every layer's outline."""
    d = DIM
    return (-d["max_width"] / 2 - pad, d["max_width"] / 2 + pad, -d["cuticle_round"] - pad, d["nail_length"] + pad)


def build_shell_mesh(name, inner, outer):
    """Closed thin shell: artwork top (material 0), inner face + edge walls (material 1)."""
    nu, nv = GRID_SHELL
    _, _, _, P, N = base_grid(nu, nv)
    top = (P + N * outer) * MM
    bot = (P + N * inner) * MM

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vt = [[bm.verts.new(top[j, i]) for i in range(nu)] for j in range(nv)]
    vb = [[bm.verts.new(bot[j, i]) for i in range(nu)] for j in range(nv)]

    def face(verts, mat):
        try:
            f = bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = mat
        f.smooth = True
        return f

    for j in range(nv - 1):
        for i in range(nu - 1):
            f = face([vt[j][i], vt[j][i + 1], vt[j + 1][i + 1], vt[j + 1][i]], 0)
            if f:
                for loop in f.loops:
                    co = loop.vert.co / MM
                    loop[uv_layer].uv = uv_of(co.x, co.y)
            face([vb[j][i], vb[j + 1][i], vb[j + 1][i + 1], vb[j][i + 1]], 1)
    # Perimeter walls: cuticle edge, both sides, tip row.
    ring = [(0, i) for i in range(nu)] + [(j, nu - 1) for j in range(1, nv)] + \
           [(nv - 1, i) for i in range(nu - 2, -1, -1)] + [(j, 0) for j in range(nv - 2, 0, -1)]
    for k in range(len(ring)):
        (j0, i0), (j1, i1) = ring[k], ring[(k + 1) % len(ring)]
        f = face([vt[j0][i0], vb[j0][i0], vb[j1][i1], vt[j1][i1]], 1)
        if f:
            f.smooth = False
    # The tip row collapses to a point: weld it and drop the zero-area faces.
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4 * MM)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5 * MM)
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def pattern_mask(pattern, x, y, edge_dist):
    """Boolean mask of where adhesive is drawn for each concept pattern (cell centres, mm)."""
    inset = DIM["interface_edge_inset"]
    inside = edge_dist > inset
    if pattern == "film":
        return inside
    if pattern == "ring":
        return inside & (edge_dist < inset + 1.6)
    if pattern == "dots":
        pitch, r = 1.8, 0.55
        row = np.round(y / (pitch * 0.866))
        xs = x - (row % 2) * pitch / 2
        dx = xs - np.round(xs / pitch) * pitch
        dy = y - row * pitch * 0.866
        return inside & (dx * dx + dy * dy < r * r)
    if pattern == "stripes":
        return inside & ((np.floor((x + 50) / 1.4) % 2) == 0)
    raise ValueError(pattern)


def build_interface_mesh(name, inner, outer, pattern):
    """Thin double-sided sheet of only the cells the pattern covers, centred in the interface gap."""
    nu, nv = GRID_ADHESIVE
    U, V, hw, P, N = base_grid(nu, nv)
    e = 0.1 * (outer - inner)  # stay just inside the gap so faces never coincide with the shells
    top, bot = (P + N * (outer - e)) * MM, (P + N * (inner + e)) * MM
    d = DIM
    y_cut = -d["cuticle_round"] * (1 - U * U)
    edge = np.minimum((1 - np.abs(U)) * hw, P[..., 1] - y_cut)
    edge = np.minimum(edge, (d["nail_length"] - P[..., 1]) + 0.0 * U)  # tip
    # Cell centres
    cx = (P[:-1, :-1, 0] + P[1:, 1:, 0]) / 2
    cy = (P[:-1, :-1, 1] + P[1:, 1:, 1]) / 2
    ce = np.minimum.reduce([edge[:-1, :-1], edge[1:, 1:], edge[:-1, 1:], edge[1:, :-1]])
    mask = pattern_mask(pattern, cx, cy, ce)

    bm = bmesh.new()
    cache_t, cache_b = {}, {}

    def vert(cache, arr, j, i):
        if (j, i) not in cache:
            cache[(j, i)] = bm.verts.new(arr[j, i])
        return cache[(j, i)]

    for j, i in zip(*np.nonzero(mask)):
        q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
        try:
            bm.faces.new([vert(cache_t, top, a, b) for a, b in q])
            bm.faces.new([vert(cache_b, bot, a, b) for a, b in reversed(q)])
        except ValueError:
            pass
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


# =============================================================================
# 4. ARTWORK (procedural images, numpy) AND MATERIALS
# =============================================================================
def hex_rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def make_artwork(kind):
    """Return an (H, W, 3) sRGB array for a shell's top-surface design, in nail-space mm."""
    d = DIM
    n = TEXTURE_PX
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
    x0, x1, y0, y1 = art_domain()
    x, y = x0 + u * (x1 - x0), y0 + v * (y1 - y0)
    L, W = d["nail_length"], d["max_width"]
    img = np.zeros((n, n, 3))
    rng = np.random.default_rng(7)

    def paint(mask, col, alpha=1.0):
        img[mask] = img[mask] * (1 - alpha) + hex_rgb(col) * alpha

    if kind == "bare_blush":
        t = np.clip(y / L, 0, 1)[..., None]
        img[:] = hex_rgb("#E3AEB3") * (1 - t) + hex_rgb("#F2C9CC") * t
    elif kind == "petal_french":
        img[:] = hex_rgb("#F6D3DA")
        smile = L - 3.4 + 1.6 * (x / (W / 2)) ** 2
        paint(y > smile, "#FFFDFB")
        paint(np.abs(y - smile) < 0.09, "#D99A9E")          # thin rose-gold smile line
    elif kind == "rose_polka":
        img[:] = hex_rgb("#E8879C")
        pitch = 2.1
        row = np.round(y / (pitch * 0.866))
        xs = x - (row % 2) * pitch / 2
        dx, dy = xs - np.round(xs / pitch) * pitch, y - row * pitch * 0.866
        paint(dx * dx + dy * dy < 0.42 ** 2, "#FFF6F8")
    elif kind == "berry_ombre":
        t = np.clip((y - 1.0) / (L - 2.0), 0, 1)[..., None] ** 1.3
        img[:] = hex_rgb("#F8CADA") * (1 - t) + hex_rgb("#A8285A") * t
        sparkle = rng.random((n, n)) > 0.9985
        paint(sparkle & (t[..., 0] > 0.4), "#FFE3EE", 0.9)
    elif kind == "fuchsia_heart":
        img[:] = hex_rgb("#E0457B")
        hx, hy = x / 2.2, (y - 6.4) / 2.2                    # heart centred on the nail
        near = hx * hx + hy * hy < 3.0  # the implicit curve has spurious far-field branches
        heart = near & ((hx * hx + hy * hy - 1) ** 3 - hx * hx * hy ** 3 < 0)
        rim = near & ((hx * hx + hy * hy - 1.25) ** 3 - hx * hx * hy ** 3 * 1.4 < 0)
        paint(rim & ~heart, "#F4D27A")                        # gold outline
        paint(heart, "#FFF1F5")
        sparkle = rng.random((n, n)) > 0.997
        paint(sparkle & ~rim, "#F4D27A", 0.95)
    else:
        raise ValueError(kind)
    return np.clip(img, 0, 1)


def artwork_image(kind, tex_dir):
    rgb = make_artwork(kind)
    n = TEXTURE_PX
    img = bpy.data.images.new(f"Art_{kind}", n, n, alpha=False)
    px = np.concatenate([rgb, np.ones((n, n, 1))], axis=-1).astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    path = os.path.join(tex_dir, f"art_{kind}.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def principled(name, rgb, rough=0.35, coat=0.0, alpha=1.0, metallic=0.0):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    bsdf.inputs["Alpha"].default_value = alpha
    mat.diffuse_color = (*rgb, alpha)
    return mat


def srgb_to_linear(c):
    c = np.asarray(c)
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


def shell_materials(spec, tex_dir):
    """Gel-finish artwork top plus a matching body material for the inner face and edges."""
    top = principled(f"MAT_{spec['name']}_Art", (1, 1, 1), rough=0.3, coat=0.5)
    nt = top.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = artwork_image(spec["art"], tex_dir)
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    body = principled(f"MAT_{spec['name']}_Body", srgb_to_linear(spec["rgb"]), rough=0.45)
    return top, body


# =============================================================================
# 5. SCENE HELPERS: collections, labels, cameras, lights
# =============================================================================
def new_collection(scene, name, parent=None):
    col = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(col)
    return col


def link(obj, col):
    col.objects.link(obj)
    return obj


def add_label(col, name, text, loc_mm, size_mm, face_cam, mat, align="LEFT"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.size = size_mm * MM
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = 0.0
    ob = link(bpy.data.objects.new(name, cu), col)
    ob.location = [c * MM for c in loc_mm]
    ob.data.materials.append(mat)
    no_reflections(ob)
    con = ob.constraints.new("COPY_ROTATION")  # billboard: text plane stays parallel to its camera
    con.target = face_cam
    return ob


def add_leader(col, name, p0_mm, p1_mm, mat, radius_mm=0.035):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius_mm * MM
    sp = cu.splines.new("POLY")
    sp.points.add(1)
    sp.points[0].co = (*[c * MM for c in p0_mm], 1)
    sp.points[1].co = (*[c * MM for c in p1_mm], 1)
    ob = link(bpy.data.objects.new(name, cu), col)
    ob.data.materials.append(mat)
    no_reflections(ob)
    return ob


def no_reflections(ob):
    """Annotations must not appear in the glossy nail surfaces or cast shadows."""
    ob.visible_glossy = ob.visible_shadow = ob.visible_transmission = False


def add_camera(col, name, loc_mm, target_mm, ortho_scale_mm=None, lens=100, rot=None):
    cam = bpy.data.cameras.new(name)
    cam.clip_start, cam.clip_end = 0.001, 5.0
    if ortho_scale_mm:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho_scale_mm * MM
    else:
        cam.lens = lens
    ob = link(bpy.data.objects.new(name, cam), col)
    ob.location = [c * MM for c in loc_mm]
    direction = (np.array(target_mm) - np.array(loc_mm)) * MM
    from mathutils import Vector
    ob.rotation_euler = rot if rot else Vector(direction).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_area_light(col, name, loc_mm, target_mm, power, size_mm, color=(1, 1, 1)):
    from mathutils import Vector
    li = bpy.data.lights.new(name, "AREA")
    li.energy, li.size, li.color = power, size_mm * MM, color
    ob = link(bpy.data.objects.new(name, li), col)
    ob.location = [c * MM for c in loc_mm]
    ob.rotation_euler = Vector((np.array(target_mm) - np.array(loc_mm)) * MM).to_track_quat("-Z", "Y").to_euler()
    return ob


def setup_stage(scene, col, centre_mm, floor_z_mm):
    """Seamless backdrop, soft world and a three-point area-light rig scaled to a ~15 mm product."""
    me = bpy.data.meshes.new("Backdrop")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.6)
    bm.to_mesh(me)
    bm.free()
    floor = link(bpy.data.objects.new("Backdrop_Seamless", me), col)
    floor.location = (0, 0, floor_z_mm * MM)
    floor.data.materials.append(principled("MAT_Backdrop", (0.55, 0.53, 0.54), rough=0.6))

    c = centre_mm
    add_area_light(col, "Light_Key", (c[0] + 60, c[1] - 70, c[2] + 90), c, 0.35, 80)
    add_area_light(col, "Light_Fill", (c[0] - 90, c[1] - 30, c[2] + 40), c, 0.12, 120, (1.0, 0.95, 0.97))
    add_area_light(col, "Light_Rim", (c[0] - 20, c[1] + 90, c[2] + 60), c, 0.25, 60)

    world = bpy.data.worlds.new(f"World_{scene.name}")
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.74, 0.76, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    scene.world = world


def configure_render(scene, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.film_transparent = False
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"  # colour-accurate for product artwork (AgX desaturates pinks)
    scene.view_settings.exposure = -1.1
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"


def tag(obj, **props):
    """Engineering metadata on every product object, visible in Object Properties > Custom."""
    obj["spec_status"] = SPEC_STATUS
    for k, v in props.items():
        obj[k] = v


# =============================================================================
# 6. BUILD
# =============================================================================
def build(out_dir, samples):
    tex_dir = os.path.join(out_dir, "textures")
    os.makedirs(tex_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = DIM
    shell_off, iface_off, glue_off = layer_offsets()

    # Shared mesh data: both scenes use the same geometry, so one edit updates both.
    shell_meshes, iface_meshes = [], []
    for spec, (lo, hi) in zip(SHELLS, shell_off):
        me = build_shell_mesh(f"ME_{spec['name']}", lo, hi)
        for m in shell_materials(spec, tex_dir):
            me.materials.append(m)
        shell_meshes.append(me)
    for spec, (lo, hi) in zip(INTERFACES, iface_off):
        me = build_interface_mesh(f"ME_{spec['name']}", lo, hi, spec["pattern"])
        me.materials.append(principled(f"MAT_{spec['name']}", srgb_to_linear(spec["rgb"]), rough=0.3, alpha=0.85))
        iface_meshes.append(me)
    glue_me = build_interface_mesh("ME_BaseGlue_Conventional", *glue_off, "film")
    glue_me.materials.append(principled("MAT_BaseGlue", (0.85, 0.85, 0.82), rough=0.1, alpha=0.5))

    ink = principled("MAT_LabelInk", (0.01, 0.01, 0.012), rough=1.0)
    lead = principled("MAT_Leader", (0.25, 0.22, 0.24), rough=0.8)
    centre = (0, d["nail_length"] * 0.45, 0)
    z_min = float(base_grid(*GRID_SHELL)[3][..., 2].min())  # lowest point of the shell sides
    scenes = {}

    for mode in ("Stacked", "Exploded"):
        scene = bpy.data.scenes.new(f"RevealNails_{mode}")
        configure_render(scene, samples)
        root = new_collection(scene, f"RN_{mode}")
        c_shells = new_collection(scene, f"{mode}_Shells", root)
        c_iface = new_collection(scene, f"{mode}_Adhesive_Interfaces", root)
        c_cams = new_collection(scene, f"{mode}_Cameras", root)
        c_stage = new_collection(scene, f"{mode}_Stage_Lighting", root)
        c_labels = new_collection(scene, f"{mode}_Labels", root)
        gap = d["explode_gap"] if mode == "Exploded" else 0.0
        # In the exploded view each interface floats midway between its two shells.
        z_shell = [i * gap for i in range(5)]
        z_iface = [(i + 0.5) * gap for i in range(4)]
        top_z = z_shell[-1]
        mid = (centre[0], centre[1], top_z / 2)

        shells = []
        for i, (spec, me) in enumerate(zip(SHELLS, shell_meshes)):
            ob = link(bpy.data.objects.new(f"{mode}_{spec['name']}", me), c_shells)
            ob.location.z = z_shell[i] * MM
            lo, hi = shell_off[i]
            tag(ob, layer_index=i + 1, thickness_mm=d["shell_thickness"], offset_from_natural_nail_mm=lo,
                attachment="conventional press-on glue to natural nail" if i == 0 else f"interface {'ABCD'[i - 1]} below")
            shells.append(ob)
        ifaces = []
        for k, (spec, me) in enumerate(zip(INTERFACES, iface_meshes)):
            ob = link(bpy.data.objects.new(f"{mode}_{spec['name']}", me), c_iface)
            ob.location.z = z_iface[k] * MM
            tag(ob, between_shells=f"{k + 1}-{k + 2}", thickness_mm=d["interface_thickness"],
                pattern=spec["pattern"], intended_release_rank=f"{4 - k} of 4 (1 = releases first)",
                validated=False)
            ifaces.append(ob)
        glue = link(bpy.data.objects.new(f"{mode}_BaseGlue_Conventional", glue_me), c_iface)
        glue.location.z = (-0.5 * gap if mode == "Exploded" else 0) * MM
        tag(glue, thickness_mm=d["base_glue_thickness"], note="existing press-on nail glue; not a RevealNails interface")

        # Cameras: perspective product view, orthographic top and side engineering views.
        # Top cameras are rolled 90 deg so the nail's length runs across the 16:9 frame (tip to the right).
        top_rot = (0.0, 0.0, math.pi / 2)
        yc = centre[1]
        if mode == "Stacked":
            persp = add_camera(c_cams, "Stacked_Cam_Perspective", (40, -46, 34), (0.0, yc, -1.0), lens=90)
            top = add_camera(c_cams, "Stacked_Cam_Top", (0, yc, 120), (0, yc, 0), ortho_scale_mm=27, rot=top_rot)
            side = add_camera(c_cams, "Stacked_Cam_Side", (120, yc, -2.9), (0, yc, -2.9), ortho_scale_mm=28)
        else:
            persp = add_camera(c_cams, "Exploded_Cam_Perspective", (70, -95, 62), (3.5, yc - 0.5, top_z / 2 - 0.5), lens=62)
            top = add_camera(c_cams, "Exploded_Cam_Top", (0, yc, 200), (0, yc, 0), ortho_scale_mm=27, rot=top_rot)
            side = add_camera(c_cams, "Exploded_Cam_Side", (160, yc, top_z / 2 - 2), (0, yc, top_z / 2 - 2), ortho_scale_mm=46)
        scene.camera = persp
        floor_z = z_min - (0.5 * gap if mode == "Exploded" else 0) - 0.3
        setup_stage(scene, c_stage, mid, floor_z)

        # ---- Labels -------------------------------------------------------
        if mode == "Exploded":
            # One label per part, billboarded to the perspective camera, leader to the part's right edge.
            vv = 0.55
            x_e, y_e = float(half_width(vv)), vv * d["nail_length"]
            items = [(s["title"], shells[i].name, z_shell[i], shell_off[i][1]) for i, s in enumerate(SHELLS)]
            items += [(f["title"], ifaces[k].name, z_iface[k], iface_off[k][1]) for k, f in enumerate(INTERFACES)]
            items += [("Base: conventional press-on glue (existing method)", glue.name, -0.5 * gap, glue_off[1])]
            for title, oname, z, off in items:
                p_edge = layer_point(x_e, y_e, off) + np.array([0.1, 0, z])
                p_text = np.array([x_e + 6.0, y_e - 2.0, z + 0.6])
                add_leader(c_labels, f"Leader_{oname}", p_edge, p_text - [0.3, 0, 0], lead)
                add_label(c_labels, f"Label_{oname}", title, p_text, 0.95, persp, ink)
            add_label(c_labels, "Label_Title", "RevealNails - exploded layer architecture (Blush Reveal Collection)",
                      (-8, 0, top_z + 4.0), 1.3, persp, ink)
            add_label(c_labels, "Label_Disclaimer", DISCLAIMER, (-6, 0, -0.5 * gap - 4.5), 0.8, persp, ink)
        else:
            # Side-view legend: leaders fan out to each shell's lateral edge, at true scale.
            c_side = new_collection(scene, "Stacked_Labels_SideView", c_labels)
            c_prod = new_collection(scene, "Stacked_Labels_Product", c_labels)
            short = ["Shell 1 - base, glued to natural nail", "Shell 2 - Petal French", "Shell 3 - Rose Polka",
                     "Shell 4 - Berry Ombre", "Shell 5 - top, worn first"]
            for i, spec in enumerate(SHELLS):
                vv = 0.70 - 0.10 * i  # top shell -> leftmost point, so leaders never cross
                x_e, y_e = float(half_width(vv)), vv * d["nail_length"]
                p_edge = layer_point(x_e, y_e, sum(shell_off[i]) / 2)
                p_text = np.array([x_e + 2, -4.8, z_min - 1.0 - (4 - i) * 0.75])
                add_leader(c_side, f"Leader_Side_{spec['name']}", p_edge, p_text + [0, 7.6, 0.0], lead, 0.02)
                add_label(c_side, f"Label_Side_{spec['name']}", short[i], p_text, 0.5, side, ink)
            t_total = shell_off[-1][1] - glue_off[0]
            add_label(c_side, "Label_Side_Title",
                      f"True-scale side view - 5 shells x {d['shell_thickness']:.2f} mm + 4 interfaces x "
                      f"{d['interface_thickness']:.2f} mm + base glue {d['base_glue_thickness']:.2f} mm = {t_total:.2f} mm",
                      (8, -5.2, 3.2), 0.55, side, ink)
            add_label(c_side, "Label_Side_Disclaimer", DISCLAIMER, (8, 6.0, z_min - 3.6), 0.42, side, ink)
            add_label(c_prod, "Label_Product_Title", "RevealNails - five-layer stack (top shell: Fuchsia Heart)",
                      (-6, 2, 5.0), 0.8, persp, ink)
            add_label(c_prod, "Label_Product_Disclaimer", DISCLAIMER, (-6, 2, -5.0), 0.55, persp, ink)
        scenes[mode] = dict(scene=scene, persp=persp, top=top, side=side, shells=shells, ifaces=ifaces)

    # Spec / status note stored inside the .blend.
    txt = bpy.data.texts.new("RevealNails_SPEC_STATUS")
    txt.write(SPEC_STATUS + "\n\n" + DISCLAIMER + "\n\nEditable dimensions (mm):\n" +
              "\n".join(f"  {k} = {v}" for k, v in DIM.items()))
    return scenes


def self_check(scenes):
    """Fail loudly if the deliverable contract is broken."""
    for mode, s in scenes.items():
        shells = s["shells"]
        assert len(shells) == 5 and len({o.name for o in shells}) == 5, mode
        assert all(o.type == "MESH" and len(o.data.polygons) > 100 for o in shells), mode
        assert len(s["ifaces"]) == 4 and all(len(o.data.polygons) > 50 for o in s["ifaces"]), mode
    shell_off, iface_off, _ = layer_offsets()
    for i in range(4):  # each interface fits exactly between its two shells, no overlap
        assert shell_off[i][1] <= iface_off[i][0] < iface_off[i][1] <= shell_off[i + 1][0]
    print("SELF-CHECK OK: 2 scenes x (5 separate shell objects + 4 interfaces)")


def render(scenes, out_dir):
    jobs = [
        ("Stacked", "persp", "revealnails_stacked_product.png", "Stacked_Labels_Product"),
        ("Exploded", "persp", "revealnails_exploded_engineering.png", None),
        ("Stacked", "side", "revealnails_side_view_layers.png", "Stacked_Labels_SideView"),
        ("Stacked", "top", "revealnails_stacked_top.png", None),
    ]
    for mode, cam, fname, show in jobs:
        s = scenes[mode]
        scene = s["scene"]
        scene.camera = s[cam]
        for name in ("Stacked_Labels_Product", "Stacked_Labels_SideView"):
            if name in bpy.data.collections and mode == "Stacked":
                bpy.data.collections[name].hide_render = (name != show)
        scene.render.filepath = os.path.join(out_dir, fname)
        bpy.ops.render.render(write_still=True, scene=scene.name)
        print("rendered", fname)
    scenes["Stacked"]["scene"].camera = scenes["Stacked"]["persp"]
    for name in ("Stacked_Labels_Product", "Stacked_Labels_SideView"):
        bpy.data.collections[name].hide_render = False


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.abspath("output")
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 96
    os.makedirs(out, exist_ok=True)
    scenes = build(out, samples)
    self_check(scenes)
    if "--preview" in argv:  # quick low-res check renders
        for s in scenes.values():
            s["scene"].render.resolution_percentage = 40
    if "--no-render" not in argv:
        render(scenes, out)
    # Remove the empty default scene if one survived factory reset.
    for sc in list(bpy.data.scenes):
        if not sc.name.startswith("RevealNails_"):
            bpy.data.scenes.remove(sc)
    path = os.path.join(out, "revealnails_prototype.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("saved", path)


if __name__ == "__main__":
    main()
