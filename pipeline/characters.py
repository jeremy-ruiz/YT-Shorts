"""The Brickhollow cast. The figures themselves (joints, clothes, hair, faces) are modelled in figure.py.

Every spec is what a costume designer would write down; colours are linear RGB. build(name) returns the
animatable parts (see figure.figure). box/material/_new_mesh_object are the simple helpers the sets use.
"""
import os
import sys

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(__file__))
import figure  # noqa: E402

CHARACTERS = {  # each one has a signature look so viewers recognise them instantly (Jeremy 17.12.2026)
    "Milo": {"skin": (.84, .52, .35), "hair": (.19, .075, .028), "hair_style": "swoop", "eyes": (.10, .30, .12),
             "top": "hoodie", "shirt": (.95, .27, .03), "bottom": "jeans", "pants": (.05, .11, .30),
             "shoes": "sneaker", "shoe_color": (.68, .04, .05), "shoe_accent": (.85, .85, .83),
             "bag": (.05, .19, .60), "phones": (.02, .33, .85), "acc": ["headphones", "backpack", "bandaid"], "height": .97},
    "Juno": {"skin": (.62, .35, .21), "hair": (.03, .016, .012), "hair_style": "long", "eyes": (.22, .11, .03), "lashes": True,
             "top": "sweater", "shirt": (.36, .16, .78), "color2": (.80, .68, .95), "bottom": "skirt", "pants": (.05, .05, .09),
             "socks": (.8, .8, .78), "shoes": "sneaker", "shoe_color": (.82, .82, .8), "shoe_accent": (.36, .16, .78),
             "hat": (.24, .05, .52), "scarf": (.95, .55, .05), "acc": ["cap", "glasses", "freckles", "pins", "scarf"], "height": .95},
    "Bix": {"skin": (.86, .57, .43), "hair": (.80, .80, .78), "hair_style": "grandpa", "eyes": (.12, .28, .50), "old": True,
            "top": "cardigan", "shirt": (.22, .33, .24), "jacket": (.32, .13, .07), "collar": (.8, .8, .76), "bottom": "pants",
            "pants": (.20, .15, .10), "shoes": "boot", "shoe_color": (.18, .08, .035), "tie": (.55, .03, .06),
            "acc": ["beard", "mustache", "bowtie", "round_glasses", "watch"], "height": .99, "width": 1.05},
    "Rook": {"skin": (.88, .60, .45), "hair": (.018, .016, .02), "hair_style": "spiky", "hair_tips": (.05, .70, .18),
             "eyes": (.25, .28, .32), "top": "jacket", "shirt": (.05, .36, .12), "jacket": (.022, .022, .028), "bottom": "jeans",
             "pants": (.035, .035, .045), "shoes": "sneaker", "shoe_color": (.8, .8, .78), "shoe_accent": (.05, .5, .15),
             "acc": ["earring", "chain", "wristbands"], "height": 1.03},
    "Ava": {"skin": (.90, .63, .49), "hair": (.72, .45, .13), "hair_style": "ponytail", "eyes": (.06, .25, .55), "lashes": True,
            "hair_tips": (.7, .04, .12), "top": "blazer", "shirt": (.82, .82, .8), "jacket": (.035, .06, .22), "bottom": "skirt",
            "pants": (.18, .19, .24), "socks": (.035, .06, .22), "shoes": "boot", "shoe_color": (.03, .03, .035),
            "tie": (.6, .05, .08), "acc": ["tie", "badge", "watch"]},
    "Theo": {"skin": (.26, .135, .075), "hair": (.022, .015, .012), "hair_style": "afro", "eyes": (.12, .06, .025),
             "top": "varsity", "shirt": (.8, .8, .78), "jacket": (.02, .32, .32), "sleeve": (.82, .80, .74), "trim": (.95, .45, .05),
             "bottom": "pants", "pants": (.06, .07, .12), "shoes": "sneaker", "shoe_color": (.95, .32, .03),
             "acc": ["headband", "wristbands"], "height": 1.05},
    "Student1": {"skin": (.86, .56, .39), "hair": (.42, .13, .035), "hair_style": "crop", "eyes": (.1, .3, .12),
                 "top": "tee", "shirt": (.80, .62, .08), "fabric": "stripes", "color2": (.82, .82, .78), "bottom": "shorts",
                 "pants": (.10, .13, .22), "shoes": "sneaker", "shoe_color": (.05, .16, .5), "bag": (.55, .05, .06),
                 "acc": ["backpack", "freckles", "watch"], "height": .92},
    "Student2": {"skin": (.50, .27, .15), "hair": (.03, .017, .013), "hair_style": "braids", "eyes": (.16, .08, .03),
                 "lashes": True, "hair_tips": (.95, .5, .05), "top": "varsity", "shirt": (.82, .82, .8), "jacket": (.70, .12, .30),
                 "sleeve": (.82, .8, .76), "trim": (.82, .82, .8), "bottom": "skirt", "pants": (.05, .05, .08),
                 "shoes": "sneaker", "shoe_color": (.82, .82, .8), "shoe_accent": (.7, .12, .3), "acc": [], "height": .94},
    "Student3": {"skin": (.90, .63, .50), "hair": (.70, .52, .25), "hair_style": "sidepart", "eyes": (.07, .25, .55),
                 "top": "shirt", "shirt": (.10, .22, .60), "fabric": "plaid", "color2": (.02, .05, .18), "bottom": "pants",
                 "pants": (.26, .19, .12), "shoes": "boot", "shoe_color": (.16, .07, .03), "bag": (.08, .28, .14),
                 "acc": ["round_glasses", "backpack"], "height": .96},
    "Teacher": {"skin": (.80, .49, .33), "hair": (.10, .04, .02), "hair_style": "bun", "eyes": (.1, .28, .14), "lashes": True,
                "top": "cardigan", "shirt": (.82, .8, .74), "jacket": (.05, .30, .30), "bottom": "skirt", "pants": (.12, .07, .05),
                "socks": (.10, .05, .04), "shoes": "boot", "shoe_color": (.12, .04, .03), "acc": ["glasses", "necklace"], "height": 1.06},
    "Shopkeeper": {"skin": (.78, .47, .31), "hair": (.06, .03, .02), "hair_style": "sidepart", "eyes": (.16, .08, .03),
                   "stubble": True, "top": "shirt", "shirt": (.72, .70, .64), "fabric": "stripes", "color2": (.45, .08, .08),
                   "bottom": "pants", "pants": (.05, .05, .07), "shoes": "boot", "shoe_color": (.06, .04, .03),
                   "apron": (.06, .24, .12), "acc": ["apron", "mustache", "watch"], "height": 1.08, "width": 1.12},
    "Mom": {"skin": (.84, .52, .36), "hair": (.19, .075, .03), "hair_style": "bob", "eyes": (.10, .30, .12), "lashes": True,
            "top": "sweater", "shirt": (.60, .12, .14), "color2": (.85, .8, .72), "bottom": "jeans", "pants": (.08, .14, .30),
            "shoes": "sneaker", "shoe_color": (.8, .8, .78), "acc": ["necklace", "watch"], "height": 1.05},
    "Stranger": {"skin": (.72, .52, .42), "hair": (.03, .025, .02), "hair_style": "bald", "eyes": (.35, .38, .42),
                 "top": "coat", "shirt": (.05, .05, .06), "jacket": (.075, .08, .10), "collar": (.05, .05, .06), "bottom": "pants",
                 "pants": (.03, .03, .035), "shoes": "boot", "shoe_color": (.03, .025, .02), "acc": ["hood", "mask"], "height": 1.10},
    "Mayor": {"skin": (.88, .57, .43), "hair": (.16, .16, .17), "hair_style": "sidepart", "eyes": (.20, .24, .30), "old": True,
              "top": "blazer", "shirt": (.8, .8, .78), "jacket": (.03, .03, .05), "bottom": "pants", "pants": (.03, .03, .05),
              "shoes": "boot", "shoe_color": (.02, .02, .02), "tie": (.55, .03, .05),
              "acc": ["top_hat", "tie", "sash", "mustache", "monocle"], "height": 1.06, "width": 1.16},
}
# Milo's double for "it looks exactly like me" stories: same look, never speaks
CHARACTERS["MiloCopy"] = dict(CHARACTERS["Milo"])
CHARACTERS["JunoCopy"] = dict(CHARACTERS["Juno"])  # reflections, doubles



def register_custom(people):
    """Figures an episode brings along ("custom_characters": {name: spec}), same spec as above; JSON lists become tuples."""
    for name, spec in (people or {}).items():
        CHARACTERS[name] = {k: tuple(v) if isinstance(v, list) and k != "acc" else v for k, v in spec.items()}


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
    if rough < 0.5:  # light plastic sheen like the toy look
        bsdf.inputs["Coat Weight"].default_value = 0.25
        bsdf.inputs["Coat Roughness"].default_value = 0.15
    _materials[key] = m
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


def build_extra(name, who, exprs=None):
    """The same named character as a side figure of a set (sets.py "person"), independent of the cast."""
    return figure.figure(name, CHARACTERS[who], exprs=exprs, key=(who, "extra", tuple(exprs or ())))


def build(name, exprs=None):
    """Create character `name`; returns dict of animatable parts. Front faces -Y."""
    base = name[:-4] if name.endswith("Copy") else name
    parts = figure.figure(name, CHARACTERS[name], exprs=exprs, key=(base, tuple(exprs or ())))
    parts["phone"] = [figure.phone(name, parts["twistR"])]
    return parts
