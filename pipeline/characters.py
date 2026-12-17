import math
"""Blocky Brickhollow characters, built from primitives with bpy.

Every character is a hierarchy under one empty ("<Name>_root"):
legs and arms hang from pivot empties at hips and shoulders so they can swing.
"""
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(__file__))
import faces  # noqa: E402
from mathutils import Matrix

SKIN = (0.98, 0.70, 0.48, 1)
SHOES = (0.12, 0.12, 0.14, 1)

CHARACTERS = {  # each one has a signature look so viewers recognise them instantly (Jeremy 17.12.2026)
    "Milo": {"shirt": (1.0, 0.45, 0.10, 1), "pants": (0.15, 0.25, 0.55, 1), "shoes": (0.9, 0.15, 0.15, 1),
             "hair": (0.35, 0.20, 0.10, 1),
             "extras": ["messy_hair", "hoodie_down", "headphones", "bandaid", "backpack"]},
    "Juno": {"shirt": (0.65, 0.45, 0.95, 1), "pants": (0.20, 0.20, 0.25, 1), "shoes": (0.95, 0.95, 0.95, 1),
             "hair": (0.10, 0.07, 0.05, 1), "extras": ["cap", "glasses", "freckles", "pins", "scarf"],
             "cap": (0.45, 0.20, 0.75, 1), "scarf": (1.0, 0.8, 0.2, 1)},
    "Bix": {"shirt": (0.45, 0.55, 0.45, 1), "pants": (0.35, 0.30, 0.25, 1), "shoes": (0.35, 0.22, 0.12, 1),
            "hair": (0.92, 0.92, 0.92, 1), "extras": ["beard", "cardigan", "bowtie", "round_glasses"]},
    "Rook": {"shirt": (0.15, 0.60, 0.30, 1), "pants": (0.10, 0.10, 0.12, 1), "shoes": (0.95, 0.95, 0.95, 1),
             "hair": (0.05, 0.05, 0.05, 1), "hair_tips": (0.2, 0.9, 0.4, 1),
             "extras": ["spiky_hair", "jacket", "earring", "chain"]},
    "Ava": {"shirt": (0.12, 0.16, 0.35, 1), "pants": (0.40, 0.40, 0.44, 1), "shoes": (0.1, 0.1, 0.12, 1),
            "hair": (0.95, 0.80, 0.40, 1), "extras": ["ponytail", "blazer", "bow", "necklace"]},
    "Theo": {"shirt": (0.10, 0.55, 0.55, 1), "pants": (0.20, 0.22, 0.30, 1), "shoes": (1.0, 0.55, 0.1, 1),
             "hair": (0.08, 0.05, 0.04, 1), "skin": (0.55, 0.38, 0.26, 1),
             "extras": ["curly_hair", "varsity", "headband", "wristbands"]},
    "Student1": {"shirt": (0.85, 0.85, 0.30, 1), "pants": (0.25, 0.25, 0.30, 1),
                 "hair": (0.55, 0.30, 0.15, 1), "extras": ["messy_hair", "backpack"]},
    "Student2": {"shirt": (0.90, 0.40, 0.60, 1), "pants": (0.15, 0.15, 0.20, 1),
                 "hair": (0.15, 0.10, 0.08, 1), "skin": (0.75, 0.55, 0.40, 1), "extras": ["ponytail", "bow"]},
    "Student3": {"shirt": (0.30, 0.45, 0.85, 1), "pants": (0.35, 0.30, 0.25, 1),
                 "hair": (0.90, 0.85, 0.70, 1), "extras": ["spiky_hair", "round_glasses"]},
    "Stranger": {"shirt": (0.35, 0.36, 0.40, 1), "pants": (0.12, 0.12, 0.14, 1),
                 "hair": (0.10, 0.08, 0.06, 1), "extras": ["hood", "long_coat", "mask"]},
    "Mayor": {"shirt": (0.10, 0.10, 0.14, 1), "pants": (0.10, 0.10, 0.14, 1),
              "hair": (0.30, 0.30, 0.30, 1), "extras": ["top_hat", "tie", "sash", "mustache", "monocle"]},
}
# Milo's double for "it looks exactly like me" stories: same look, never speaks
CHARACTERS["MiloCopy"] = dict(CHARACTERS["Milo"])
CHARACTERS["JunoCopy"] = dict(CHARACTERS["Juno"])  # reflections, doubles

_materials = {}


def material(rgba, rough=0.42):
    key = (tuple(round(c, 3) for c in rgba), rough)
    if key in _materials:
        return _materials[key]
    m = bpy.data.materials.new(f"mat_{len(_materials)}")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs and rough < 0.5:  # light plastic sheen like the toy look
        bsdf.inputs["Coat Weight"].default_value = 0.25
        bsdf.inputs["Coat Roughness"].default_value = 0.15
    _materials[key] = m
    return m


def glow_material():
    if "phone_glow" in bpy.data.materials:
        return bpy.data.materials["phone_glow"]
    m = bpy.data.materials.new("phone_glow")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.6, 0.8, 1.0, 1)
    b.inputs["Emission Color"].default_value = (0.6, 0.8, 1.0, 1)
    b.inputs["Emission Strength"].default_value = 3.0
    return m


def _new_mesh_object(name, fill):
    """Create a mesh object without bpy.ops (ops refresh the whole scene each call and get slow with many objects)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    fill(bm)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def box(name, size, loc, rgba, parent=None, bevel=0.06):
    # the size is baked into the mesh, the object origin stays at the box centre (rotations pivot correctly)
    o = _new_mesh_object(name, lambda bm: bmesh.ops.create_cube(
        bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0))))
    o.location = loc
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    o.data.materials.append(material(rgba))
    if parent:
        o.parent = parent
    return o


def _round(name, r, loc, rgba, parent):
    """Small smooth ball (buttons, pins, pearls, freckles)."""
    o = _new_mesh_object(name, lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r))
    o.location = loc
    for poly in o.data.polygons:
        poly.use_smooth = True
    o.data.materials.append(material(rgba))
    o.parent = parent
    return o


def _ring(name, r, loc, rgba, parent):
    """Thin round frame facing -Y (glasses, monocle)."""
    import bmesh as _b
    def fill(bm):
        _b.ops.create_circle(bm, cap_ends=False, segments=20, radius=r)
        ret = _b.ops.extrude_edge_only(bm, edges=bm.edges[:])
        for v in [e for e in ret["geom"] if isinstance(e, _b.types.BMVert)]:
            v.co *= 1.0 + 0.045 / r
    o = _new_mesh_object(name, fill)
    o.location = loc
    o.rotation_euler = (1.5708, 0, 0)
    o.data.materials.append(material(rgba))
    o.parent = parent
    return o


def hair(name, size, loc, rgba, parent, rot=(0, 0, 0), bevel=0.2):
    """Sculpted-looking hair block: big rounded bevel with smooth (hardened) normals."""
    o = box(name, size, loc, rgba, parent, bevel=0)
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width = min(bevel, min(size) * 0.49)
    mod.segments = 4
    mod.harden_normals = True
    for poly in o.data.polygons:
        poly.use_smooth = True
    o.rotation_euler = rot
    return o


def face_plane(name, png, parent):
    """A square plane facing -Y with a transparent face texture."""
    o = _new_mesh_object(name, lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.58))
    o.rotation_euler = (1.5708, 0, 0)
    me = o.data
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v.x / 1.16 + 0.5, v.y / 1.16 + 0.5)
    key = "face_" + os.path.basename(png)
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.8
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(png)
        tex.interpolation = "Cubic"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    me.materials.append(m)
    o.parent = parent
    o.visible_shadow = False
    return o


def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def build(name):
    """Create character `name`; returns dict of animatable parts. Front faces -Y."""
    spec = CHARACTERS[name]
    skin = spec.get("skin", SKIN)
    root = empty(f"{name}_root", (0, 0, 0))
    body = empty(f"{name}_body", (0, 0, 0), root)  # bobbing happens here
    parts = {"root": root, "body": body, "meshes": []}

    def add(o):
        parts["meshes"].append(o)
        return o

    for side, x in (("L", -0.5), ("R", 0.5)):
        hip = empty(f"{name}_hip{side}", (x, 0, 2.0), body)
        add(box(f"{name}_leg{side}", (0.95, 0.95, 2.0), (0, 0, -1.0), spec["pants"], hip, 0.1))
        add(box(f"{name}_shoe{side}", (0.98, 1.05, 0.28), (0, -0.04, -1.88), spec.get("shoes", SHOES), hip, 0.1))
        parts[f"leg{side}"] = hip
        sh = empty(f"{name}_shoulder{side}", (x * 2.9, 0, 3.85), body)
        add(box(f"{name}_arm{side}", (0.95, 0.95, 1.4), (0, 0, -0.6), spec["shirt"], sh, 0.1))
        add(box(f"{name}_hand{side}", (0.9, 0.9, 0.6), (0, 0, -1.6), skin, sh, 0.12))
        parts[f"arm{side}"] = sh
        if side == "R":
            phone = add(box(f"{name}_phone", (0.55, 0.12, 0.9), (0, -0.55, -1.95), (0.05, 0.05, 0.07, 1), sh, 0.03))
            screen = add(box(f"{name}_screen", (0.45, 0.02, 0.75), (0, -0.62, -1.95), (0.6, 0.8, 1.0, 1), sh, 0))
            screen.data.materials[0] = glow_material()
            parts["phone"] = [phone, screen]

    add(box(f"{name}_torso", (2.0, 1.0, 2.0), (0, 0, 3.0), spec["shirt"], body, 0.12))
    add(box(f"{name}_neck", (0.6, 0.6, 0.2), (0, 0, 4.05), skin, body, 0.05))
    head = empty(f"{name}_head", (0, 0, 4.0), body)
    parts["head"] = head
    add(box(f"{name}_skull", (1.3, 1.22, 1.22), (0, 0, 0.62), skin, head, bevel=0.28))
    # drawn face: one plane per expression (closed/open), render.py shows one at a time
    parts["faces"] = {}
    for key, png in faces.textures().items():
        f = face_plane(f"{name}_face_{key[0]}_{int(key[1])}", png, head)
        f.location = (0, -0.615, 0.66)
        parts["faces"][key] = f
        parts["meshes"].append(f)
    mouth = empty(f"{name}_mouth", (0, -0.61, 0.38), head)  # kept so old keyframes still work
    parts["mouth"] = mouth

    ex = spec["extras"]
    H = spec["hair"]
    if "messy_hair" in ex:  # rounded side-parted mop with a swoop over the forehead
        add(hair(f"{name}_hair", (1.46, 1.4, 0.55), (0, 0.04, 1.22), H, head, bevel=0.24))
        add(hair(f"{name}_hairback", (1.46, 0.42, 1.0), (0, 0.5, 0.82), H, head, bevel=0.18))
        for x in (-0.7, 0.7):
            add(hair(f"{name}_side{x}", (0.16, 1.1, 0.62), (x, 0.08, 0.92), H, head, bevel=0.07))
        add(hair(f"{name}_fringe", (1.0, 0.34, 0.36), (-0.18, -0.58, 1.08), H, head, rot=(0, 0.18, 0), bevel=0.15))
    if "spiky_hair" in ex:
        add(hair(f"{name}_hair", (1.42, 1.36, 0.36), (0, 0.04, 1.24), H, head, bevel=0.15))
        for i, x in enumerate((-0.42, 0.0, 0.42)):
            add(hair(f"{name}_spike{i}", (0.36, 0.5, 0.55), (x, -0.1, 1.48), H, head,
                     rot=(0.35, 0.3 * (i - 1), 0), bevel=0.12))
    if "cap" in ex:
        add(box(f"{name}_hair", (1.3, 1.25, 0.6), (0, 0.1, 0.95), spec["hair"], head))
        add(box(f"{name}_cap", (1.35, 1.3, 0.35), (0, 0, 1.3), spec["cap"], head))
        add(box(f"{name}_visor", (1.1, 0.6, 0.08), (0, -0.85, 1.15), spec["cap"], head))
    if "glasses" in ex:
        for x in (-0.27, 0.27):
            add(box(f"{name}_lens{x}", (0.36, 0.04, 0.3), (x, -0.64, 0.72), (0.1, 0.1, 0.1, 1), head, 0))
        for x in (-0.27, 0.27):
            add(box(f"{name}_glass{x}", (0.26, 0.05, 0.2), (x, -0.65, 0.72), (0.75, 0.9, 1.0, 1), head, 0))
    if "beard" in ex:
        add(hair(f"{name}_hair", (1.4, 1.34, 0.36), (0, 0.08, 1.24), H, head, bevel=0.16))
        for x in (-0.72, 0.72):  # puffy swept-back sides
            add(hair(f"{name}_puff{x}", (0.3, 1.0, 0.55), (x, 0.15, 0.95), H, head, bevel=0.14))
        add(hair(f"{name}_beard", (1.1, 0.32, 0.44), (0, -0.55, 0.12), H, head, bevel=0.14))
    if "ponytail" in ex:
        add(hair(f"{name}_hair", (1.46, 1.4, 0.46), (0, 0.05, 1.24), H, head, bevel=0.2))
        add(hair(f"{name}_hairback", (1.46, 0.4, 1.15), (0, 0.55, 0.8), H, head, bevel=0.16))
        for x in (-0.7, 0.7):
            add(hair(f"{name}_side{x}", (0.16, 0.9, 0.9), (x, 0.15, 0.82), H, head, bevel=0.07))
        add(hair(f"{name}_fringe", (1.2, 0.3, 0.3), (0, -0.6, 1.12), H, head, bevel=0.13))
        add(hair(f"{name}_tail", (0.5, 0.5, 1.1), (0, 0.95, 0.45), H, head, rot=(-0.3, 0, 0), bevel=0.22))
    if "curly_hair" in ex:
        for i, (x, z) in enumerate(((-0.4, 1.32), (0.0, 1.38), (0.4, 1.32), (-0.55, 1.05), (0.55, 1.05))):
            add(hair(f"{name}_curl{i}", (0.6, 1.3, 0.55), (x, 0.08, z), H, head, bevel=0.26))
    if "blazer" in ex:
        add(box(f"{name}_shirtfront", (0.7, 0.05, 1.7), (0, -0.51, 3.1), (0.95, 0.95, 0.95, 1), body, 0))
        add(box(f"{name}_tie", (0.2, 0.06, 1.1), (0, -0.53, 3.35), (0.75, 0.12, 0.15, 1), body, 0))
        add(box(f"{name}_badge", (0.3, 0.06, 0.3), (0.6, -0.53, 3.5), (0.95, 0.8, 0.2, 1), body, 0))
    if "varsity" in ex:
        for x in (-0.55, 0.55):
            add(box(f"{name}_stripe{x}", (0.25, 0.05, 1.9), (x, -0.51, 3.0), (0.95, 0.95, 0.95, 1), body, 0))
    if "hood" in ex:
        hood = spec["shirt"]
        add(box(f"{name}_hood_top", (1.45, 1.4, 0.25), (0, 0.05, 1.3), hood, head))
        add(box(f"{name}_hood_back", (1.45, 0.3, 1.35), (0, 0.6, 0.65), hood, head))
        for x in (-0.68, 0.68):
            add(box(f"{name}_hood_side{x}", (0.12, 1.3, 1.3), (x, 0.0, 0.65), hood, head, 0))
    if "top_hat" in ex:
        add(box(f"{name}_brim", (1.7, 1.6, 0.12), (0, 0, 1.25), (0.05, 0.05, 0.05, 1), head))
        add(box(f"{name}_hat", (1.15, 1.1, 1.1), (0, 0, 1.85), (0.05, 0.05, 0.05, 1), head))
        add(box(f"{name}_band", (1.17, 1.12, 0.18), (0, 0, 1.4), (0.7, 0.1, 0.1, 1), head, 0))
    if "sash" in ex:  # diagonal ceremonial sash with gold trim and medal
        sa = add(box(f"{name}_sash", (0.42, 1.08, 2.7), (0.05, 0, 3.05), (0.8, 0.1, 0.12, 1), body, 0.03))
        sa.rotation_euler = (0, 0.62, 0)
        for d in (-0.23, 0.23):
            g = add(box(f"{name}_sashtrim{d}", (0.06, 1.1, 2.7), (0.05 + d * 0.81, 0, 3.05 - d * 0.58),
                        (0.95, 0.75, 0.2, 1), body, 0))
            g.rotation_euler = (0, 0.62, 0)
        add(box(f"{name}_medal", (0.34, 0.1, 0.34), (0.45, -0.58, 2.6), (0.98, 0.8, 0.2, 1), body, 0.06))
    if "tie" in ex:
        add(box(f"{name}_shirtfront", (0.6, 0.05, 1.6), (0, -0.51, 3.15), (0.95, 0.95, 0.95, 1), body, 0))
        add(box(f"{name}_tie", (0.22, 0.06, 1.2), (0, -0.53, 3.3), (0.75, 0.1, 0.1, 1), body, 0))
    # ---- signature features
    def ex_box(tag, size, loc, col, parent=body, bev=0.04, rot=None):
        o = add(box(f"{name}_{tag}", size, loc, col, parent, bev))
        if rot:
            o.rotation_euler = rot
        return o
    shirt = spec["shirt"]
    darker = tuple(c * 0.7 for c in shirt[:3]) + (1,)
    gold, white, black = (0.95, 0.78, 0.2, 1), (0.96, 0.96, 0.96, 1), (0.06, 0.06, 0.07, 1)
    if "hoodie_down" in ex:  # hood resting on the back + drawstrings + front pocket
        add(hair(f"{name}_hood", (1.7, 0.6, 0.7), (0, 0.55, 3.75), darker, body, bevel=0.25))
        for x in (-0.25, 0.25):
            ex_box(f"string{x}", (0.06, 0.05, 0.7), (x, -0.53, 3.5), white, bev=0)
        ex_box("pocket", (1.2, 0.05, 0.5), (0, -0.52, 2.45), darker, bev=0.03)
    if "headphones" in ex:  # around the neck
        add(hair(f"{name}_phones_band", (1.5, 1.2, 0.18), (0, 0.0, 4.08), black, body, bevel=0.08))
        for x in (-0.7, 0.7):
            add(hair(f"{name}_phones_cup{x}", (0.3, 0.55, 0.55), (x, -0.35, 4.05), (0.15, 0.6, 1.0, 1), body,
                     bevel=0.12))
    if "backpack" in ex:
        add(hair(f"{name}_pack", (1.5, 0.7, 1.7), (0, 0.85, 3.0), (0.2, 0.45, 0.85, 1), body, bevel=0.2))
        for x in (-0.6, 0.6):
            ex_box(f"strap{x}", (0.18, 0.05, 1.9), (x, -0.52, 3.0), (0.15, 0.3, 0.6, 1), bev=0)
    if "scarf" in ex:
        add(hair(f"{name}_scarf", (1.3, 1.15, 0.35), (0, 0, 4.05), spec.get("scarf", gold), body, bevel=0.14))
        ex_box("scarf_end", (0.35, 0.12, 1.0), (0.35, -0.58, 3.55), spec.get("scarf", gold), bev=0.05)
    if "pins" in ex:
        for i, (x, z, c) in enumerate(((-0.6, 3.55, (1, 0.3, 0.4, 1)), (-0.35, 3.25, (0.3, 0.9, 1, 1)),
                                       (-0.65, 3.0, gold))):
            add(_round(f"{name}_pin{i}", 0.13, (x, -0.53, z), c, body))
    if "cardigan" in ex:  # open cardigan with buttons over the shirt
        cc = (0.6, 0.35, 0.25, 1)
        for x in (-0.62, 0.62):
            ex_box(f"cardi{x}", (0.8, 0.08, 2.0), (x, -0.52, 3.0), cc, bev=0.02)
        for z in (2.5, 2.9, 3.3):
            add(_round(f"{name}_btn{z}", 0.07, (-0.3, -0.57, z), gold, body))
        for side in ("L", "R"):
            pass
    if "bowtie" in ex:
        for x in (-0.17, 0.17):
            ex_box(f"bow{x}", (0.3, 0.1, 0.26), (x, -0.56, 3.85), (0.8, 0.1, 0.15, 1), bev=0.05,
                   rot=(0, 0.4 if x > 0 else -0.4, 0))
        ex_box("bowknot", (0.12, 0.12, 0.14), (0, -0.58, 3.85), (0.6, 0.05, 0.1, 1), bev=0.03)
    if "round_glasses" in ex:
        for x in (-0.27, 0.27):
            o = add(_ring(f"{name}_rg{x}", 0.19, (x, -0.66, 0.72), (0.15, 0.1, 0.05, 1), head))
        ex_box("rgbridge", (0.16, 0.04, 0.04), (0, -0.66, 0.74), (0.15, 0.1, 0.05, 1), parent=head, bev=0)
    if "jacket" in ex:  # open leather jacket with collar
        jc = (0.12, 0.12, 0.14, 1)
        for x in (-0.7, 0.7):
            ex_box(f"jack{x}", (0.65, 1.06, 2.05), (x, 0, 3.0), jc, bev=0.05)
            ex_box(f"collar{x}", (0.5, 0.15, 0.55), (x * 0.6, -0.55, 3.8), jc, bev=0.04,
                   rot=(0, 0.5 if x > 0 else -0.5, 0))
        ex_box("zip", (0.05, 0.03, 1.9), (-0.38, -0.54, 3.0), (0.75, 0.75, 0.78, 1), bev=0)
    if "chain" in ex:
        for i in range(7):
            add(_round(f"{name}_chain{i}", 0.06, (0.5 + i * 0.07, -0.53, 2.35 - abs(i - 3) * 0.05),
                       (0.8, 0.8, 0.85, 1), body))
    if "earring" in ex:
        add(_round(f"{name}_earring", 0.09, (0.68, -0.1, 0.35), (0.85, 0.85, 0.9, 1), head))
    if spec.get("hair_tips"):  # dyed spike tips
        for i, x in enumerate((-0.42, 0.0, 0.42)):
            add(hair(f"{name}_tip{i}", (0.3, 0.3, 0.22), (x, -0.2, 1.78), spec["hair_tips"], head,
                     rot=(0.35, 0.3 * (i - 1), 0), bevel=0.1))
    if "bow" in ex:  # big hair bow on top
        bc = (1.0, 0.3, 0.5, 1)
        for x in (-0.28, 0.28):
            add(hair(f"{name}_hbow{x}", (0.45, 0.2, 0.35), (x + 0.3, 0.2, 1.55), bc, head,
                     rot=(0, 0.35 if x > 0 else -0.35, 0), bevel=0.09))
        add(hair(f"{name}_hbowk", (0.18, 0.22, 0.18), (0.3, 0.2, 1.55), bc, head, bevel=0.06))
    if "necklace" in ex:
        for i in range(9):
            a = -0.7 + i * 0.175
            add(_round(f"{name}_pearl{i}", 0.07, (math.sin(a) * 0.55, -0.53, 3.95 - math.cos(a) * 0.35 + 0.3),
                       white, body))
    if "headband" in ex:
        add(hair(f"{name}_hband", (1.38, 1.3, 0.2), (0, 0.0, 1.02), (1.0, 0.25, 0.25, 1), head, bevel=0.08))
    if "wristbands" in ex:
        for side in ("L", "R"):
            sh = parts[f"arm{side}"]
            add(box(f"{name}_wb{side}", (1.0, 1.0, 0.25), (0, 0, -1.2), (1.0, 0.25, 0.25, 1), sh, 0.05))
    if "long_coat" in ex:
        add(box(f"{name}_coat", (2.1, 1.1, 1.4), (0, 0, 1.6), spec["shirt"], body, 0.08))
        ex_box("coatbelt", (2.12, 1.12, 0.18), (0, 0, 2.3), black, bev=0)
    if "mask" in ex:  # face covered up to the nose: only the eyes show
        add(box(f"{name}_mask", (1.34, 0.08, 0.55), (0, -0.64, 0.3), (0.12, 0.12, 0.14, 1), head, 0.04))
    if "mustache" in ex:
        for x in (-0.18, 0.18):
            add(hair(f"{name}_stache{x}", (0.4, 0.14, 0.16), (x, -0.66, 0.45), spec["hair"], head,
                     rot=(0, -0.25 if x > 0 else 0.25, 0), bevel=0.06))
    if "monocle" in ex:
        add(_ring(f"{name}_mono", 0.2, (0.27, -0.67, 0.72), gold, head))
        ex_box("monochain", (0.03, 0.03, 0.6), (0.45, -0.66, 0.4), gold, parent=head, bev=0)
    if "bandaid" in ex:
        ex_box("bandaid", (0.32, 0.03, 0.13), (0.38, -0.63, 0.5), (0.95, 0.78, 0.6, 1), parent=head, bev=0.02,
               rot=(0, 0.4, 0))
    if "freckles" in ex:
        for i, (x, z) in enumerate(((-0.38, 0.5), (-0.3, 0.45), (-0.45, 0.43), (0.38, 0.5), (0.3, 0.45),
                                    (0.45, 0.43))):
            add(_round(f"{name}_freck{i}", 0.025, (x, -0.625, z), (0.65, 0.35, 0.2, 1), head))
    return parts
