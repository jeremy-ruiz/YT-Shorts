"""Blocky Brickhollow characters, built from primitives with bpy.

Every character is a hierarchy under one empty ("<Name>_root"):
legs and arms hang from pivot empties at hips and shoulders so they can swing.
"""
import bpy
from mathutils import Matrix

SKIN = (1.0, 0.80, 0.62, 1)

CHARACTERS = {
    "Milo": {"shirt": (1.0, 0.45, 0.10, 1), "pants": (0.15, 0.25, 0.55, 1),
             "hair": (0.35, 0.20, 0.10, 1), "extras": ["messy_hair"]},
    "Juno": {"shirt": (0.65, 0.45, 0.95, 1), "pants": (0.20, 0.20, 0.25, 1),
             "hair": (0.10, 0.07, 0.05, 1), "extras": ["cap", "glasses"],
             "cap": (0.45, 0.20, 0.75, 1)},
    "Bix": {"shirt": (0.45, 0.55, 0.45, 1), "pants": (0.35, 0.30, 0.25, 1),
            "hair": (0.92, 0.92, 0.92, 1), "extras": ["beard"]},
    "Rook": {"shirt": (0.15, 0.60, 0.30, 1), "pants": (0.10, 0.10, 0.12, 1),
             "hair": (0.05, 0.05, 0.05, 1), "extras": ["spiky_hair"]},
    "Mayor": {"shirt": (0.10, 0.10, 0.14, 1), "pants": (0.10, 0.10, 0.14, 1),
              "hair": (0.30, 0.30, 0.30, 1), "extras": ["top_hat", "tie"]},
}

_materials = {}


def material(rgba, rough=0.65):
    key = (tuple(round(c, 3) for c in rgba), rough)
    if key in _materials:
        return _materials[key]
    m = bpy.data.materials.new(f"mat_{len(_materials)}")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    _materials[key] = m
    return m


def box(name, size, loc, rgba, parent=None, bevel=0.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = name
    # bake the size into the mesh, keep the object origin at the box centre (so rotations pivot correctly)
    o.data.transform(Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    o.location = loc
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    o.data.materials.append(material(rgba))
    if parent:
        o.parent = parent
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
    root = empty(f"{name}_root", (0, 0, 0))
    body = empty(f"{name}_body", (0, 0, 0), root)  # bobbing happens here
    parts = {"root": root, "body": body, "meshes": []}

    def add(o):
        parts["meshes"].append(o)
        return o

    for side, x in (("L", -0.5), ("R", 0.5)):
        hip = empty(f"{name}_hip{side}", (x, 0, 2.0), body)
        add(box(f"{name}_leg{side}", (0.95, 0.95, 2.0), (0, 0, -1.0), spec["pants"], hip))
        parts[f"leg{side}"] = hip
        sh = empty(f"{name}_shoulder{side}", (x * 3.0, 0, 3.85), body)
        add(box(f"{name}_arm{side}", (0.95, 0.95, 1.9), (0, 0, -0.85), spec["shirt"], sh))
        add(box(f"{name}_hand{side}", (0.9, 0.9, 0.3), (0, 0, -1.9), SKIN, sh))
        parts[f"arm{side}"] = sh

    add(box(f"{name}_torso", (2.0, 1.0, 2.0), (0, 0, 3.0), spec["shirt"], body))
    head = empty(f"{name}_head", (0, 0, 4.0), body)
    parts["head"] = head
    add(box(f"{name}_skull", (1.25, 1.2, 1.2), (0, 0, 0.62), SKIN, head, bevel=0.15))
    for x in (-0.25, 0.25):
        add(box(f"{name}_eye{x}", (0.14, 0.05, 0.24), (x, -0.61, 0.72), (0.03, 0.03, 0.03, 1), head, 0))
    mouth = add(box(f"{name}_mouth", (0.42, 0.05, 0.08), (0, -0.61, 0.38), (0.25, 0.05, 0.05, 1), head, 0))
    parts["mouth"] = mouth

    ex = spec["extras"]
    if "messy_hair" in ex:
        add(box(f"{name}_hair", (1.35, 1.3, 0.35), (0, 0.05, 1.3), spec["hair"], head))
        add(box(f"{name}_fringe", (0.6, 0.2, 0.3), (-0.25, -0.6, 1.12), spec["hair"], head))
    if "spiky_hair" in ex:
        add(box(f"{name}_hair", (1.32, 1.28, 0.25), (0, 0.04, 1.28), spec["hair"], head))
        for i, x in enumerate((-0.4, 0.0, 0.4)):
            s = add(box(f"{name}_spike{i}", (0.3, 0.3, 0.45), (x, 0.0, 1.5), spec["hair"], head))
            s.rotation_euler = (0, 0.35 * (i - 1), 0.78)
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
        add(box(f"{name}_hair", (1.3, 1.25, 0.2), (0, 0.05, 1.28), spec["hair"], head))
        add(box(f"{name}_beard", (1.1, 0.35, 0.75), (0, -0.55, 0.05), spec["hair"], head))
        add(box(f"{name}_brow", (0.9, 0.1, 0.12), (0, -0.62, 0.92), spec["hair"], head, 0))
        mouth.location.z = 0.33
    if "top_hat" in ex:
        add(box(f"{name}_brim", (1.7, 1.6, 0.12), (0, 0, 1.25), (0.05, 0.05, 0.05, 1), head))
        add(box(f"{name}_hat", (1.15, 1.1, 1.1), (0, 0, 1.85), (0.05, 0.05, 0.05, 1), head))
        add(box(f"{name}_band", (1.17, 1.12, 0.18), (0, 0, 1.4), (0.7, 0.1, 0.1, 1), head, 0))
    if "tie" in ex:
        add(box(f"{name}_shirtfront", (0.6, 0.05, 1.6), (0, -0.51, 3.15), (0.95, 0.95, 0.95, 1), body, 0))
        add(box(f"{name}_tie", (0.22, 0.06, 1.2), (0, -0.53, 3.3), (0.75, 0.1, 0.1, 1), body, 0))
    return parts
