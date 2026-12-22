"""Small mesh kit for detailed models: rounded boxes, lofts, tubes, shells.

Everything that belongs to one rigid part (a head, a forearm, a car body) is collected in one Geo and becomes ONE
mesh object, so a figure with hundreds of details still costs only a dozen objects.
"""
import math

import bpy
import numpy as np


def _area_normals(v, faces):
    n, size = np.zeros_like(v), {}
    for f in faces:
        size.setdefault(len(f), []).append(f)
    for k, fs in size.items():
        F = np.array(fs)
        p = v[F]
        d = p[:, 1:] - p[:, :1]
        a, b = d[:, :-1], d[:, 1:]
        c = np.stack([a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1], a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2],
                      a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]], -1).sum(1)
        np.add.at(n, F.ravel(), np.repeat(c, k, axis=0))
    ln = np.linalg.norm(n, axis=1)
    ln[ln < 1e-12] = 1
    return n / ln[:, None]


def rot(rx=0.0, ry=0.0, rz=0.0):
    cx, sx, cy, sy, cz, sz = (math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz))
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


class Geo:
    def __init__(self):
        self.v, self.n, self.f, self.m, self.mats, self.count = [], [], [], [], [], 0

    def _mat(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def add(self, verts, faces, mat, at=(0, 0, 0), r=(0, 0, 0), flat=False):
        v = np.asarray(verts, float)
        if flat:  # hard edges: every face gets its own corners
            nv, nf = [], []
            for f in faces:
                nf.append(tuple(range(len(nv), len(nv) + len(f))))
                nv.extend(v[list(f)])
            v, faces = np.array(nv), nf
        n = _area_normals(v, faces)
        if any(r):
            R = rot(*r)
            v, n = v @ R.T, n @ R.T
        v = v + np.asarray(at, float)
        k = self._mat(mat)
        self.v.append(v)
        self.n.append(n)
        self.f.extend(tuple(i + self.count for i in f) for f in faces)
        self.m.extend([k] * len(faces))
        self.count += len(v)
        return self

    # ---- shapes
    def box(self, size, at, mat, r=(0, 0, 0)):
        """Plain sharp box: boards, bars, bricks (cheap, for parts too small to need rounded edges)."""
        x, y, z = (c / 2 for c in size)
        v = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        return self.add(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, at, r, flat=True)

    def poly(self, front, depth, mat, at=(0, 0, 0), r=(0, 0, 0)):
        """Flat panel: outline [(x, z)] counter-clockwise seen from -y, `depth` thick (towards +y)."""
        k = len(front)
        v = [(x, 0, z) for x, z in front] + [(x, depth, z) for x, z in front]
        return self.add(v, [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))]
                        + [((i + 1) % k, i, i + k, (i + 1) % k + k) for i in range(k)], mat, at, r, flat=True)

    def rbox(self, size, at, mat, rad=0.08, r=(0, 0, 0), seg=3, top=(1, 1)):
        """Box with truly rounded edges; top = scale of the upper end (taper)."""
        v, f = rounded_box(size, rad, seg)
        if top != (1, 1):
            t = (v[:, 2] / size[2] + 0.5)[:, None]
            v[:, :2] *= 1 + (np.array(top) - 1) * t
        return self.add(v, f, mat, at, r)

    def ball(self, rad, at, mat, scale=(1, 1, 1), r=(0, 0, 0), seg=12):
        v, f = sphere(seg)
        return self.add(v * rad * np.array(scale), f, mat, at, r)

    def cyl(self, rad, h, at, mat, r=(0, 0, 0), seg=20, r2=None, edge=None):
        """Cylinder along z with a small rounded edge; r2 = upper radius."""
        r2 = rad if r2 is None else r2
        e = min(edge if edge is not None else 0.12 * min(rad, r2), h * 0.45)
        rows = [(-h / 2, max(rad - e, 0.001)), (-h / 2 + e * 0.3, rad - e * 0.3), (-h / 2 + e, rad),
                (h / 2 - e, r2), (h / 2 - e * 0.3, r2 - e * 0.3), (h / 2, max(r2 - e, 0.001))]
        return self.zloft([(z, q, q) for z, q in rows], mat, at, r, e=2, seg=seg)

    def torus(self, R, q, at, mat, r=(0, 0, 0), seg=24, arc=(0, 360), sc=(1, 1)):
        a0, a1 = map(math.radians, arc)
        closed = abs(arc[1] - arc[0]) >= 360
        cnt = seg if closed else max(4, int(seg * abs(arc[1] - arc[0]) / 360) + 1)
        pts = [(R * sc[0] * math.cos(a0 + (a1 - a0) * i / (cnt if closed else cnt - 1)),
                R * sc[1] * math.sin(a0 + (a1 - a0) * i / (cnt if closed else cnt - 1)), 0) for i in range(cnt)]
        return self.tube(pts, q, mat, at, r, closed=closed)

    def tube(self, pts, q, mat, at=(0, 0, 0), r=(0, 0, 0), closed=False, seg=8, flat=None, ref=None):
        """Tube along points. q = radius or list; flat = (width, thickness) radii with width along ref."""
        P = np.asarray(pts, float)
        k = len(P)
        q = [q] * k if np.isscalar(q) else list(q)
        rings, a1 = [], None
        for i in range(k):
            a, b = (P[(i - 1) % k], P[(i + 1) % k]) if closed else (P[max(i - 1, 0)], P[min(i + 1, k - 1)])
            t = (b - a) / (np.linalg.norm(b - a) + 1e-9)
            base = np.asarray(ref, float) if ref is not None else (a1 if a1 is not None else
                                                                 np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0]))
            a1 = base - t * np.dot(base, t)
            a1 /= np.linalg.norm(a1) + 1e-9
            a2 = np.cross(t, a1)
            w, h = (flat[0] * q[i], flat[1] * q[i]) if flat else (q[i], q[i])
            rings.append((P[i], a1, a2, w, h))
        return self.rings(rings, mat, 2 if not flat else 3, seg, at, r, closed)

    def rings(self, rings, mat, e=2.0, seg=12, at=(0, 0, 0), r=(0, 0, 0), closed=False, cap=True):
        """Skin over cross-sections [(centre, axis1, axis2, r1, r2)], superellipse exponent e."""
        a = np.arange(seg) * 2 * math.pi / seg
        cs, sn = np.cos(a), np.sin(a)
        ux, uy = np.sign(cs) * np.abs(cs) ** (2 / e), np.sign(sn) * np.abs(sn) ** (2 / e)
        v = np.concatenate([np.asarray(c) + np.outer(ux * r1, a1) + np.outer(uy * r2, a2) for c, a1, a2, r1, r2 in rings])
        k = len(rings)
        f = [(i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % k) * seg + (j + 1) % seg, ((i + 1) % k) * seg + j)
             for i in range(k if closed else k - 1) for j in range(seg)]
        if cap and not closed:
            f += [tuple(range(seg - 1, -1, -1)), tuple((k - 1) * seg + j for j in range(seg))]
        return self.add(v, f, mat, at, r)

    def zloft(self, prof, mat, at=(0, 0, 0), r=(0, 0, 0), e=4.0, seg=28, cap=True):
        """Loft along z: prof = [(z, rx, ry[, cx, cy])]."""
        X, Y = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
        prof = sorted(prof, key=lambda p: p[0])
        return self.rings([((p[3] if len(p) > 3 else 0, p[4] if len(p) > 4 else 0, p[0]), X, Y, p[1], p[2])
                           for p in prof], mat, e, seg, at, r, cap=cap)

    def shell(self, prof, mat, off=0.05, keep=None, e=4.0, seg=64, at=(0, 0, 0), r=(0, 0, 0)):
        """Garment around a zloft profile: open at both ends, `off` thick, cut open where keep(deg, z) is False
        (deg: 0 = right (+x), 90 = back (+y), -90 = front)."""
        prof = resample(sorted(prof, key=lambda p: p[0]), 24)
        a = np.arange(seg) * 2 * math.pi / seg
        cs, sn = np.cos(a), np.sin(a)
        ux, uy = np.sign(cs) * np.abs(cs) ** (2 / e), np.sign(sn) * np.abs(sn) ** (2 / e)
        def surf(o):
            return np.concatenate([np.stack([p[3] + ux * (p[1] + o), p[4] + uy * (p[2] + o), np.full(seg, p[0])], 1) for p in prof])
        quads = []
        for i in range(len(prof) - 1):
            zc = (prof[i][0] + prof[i + 1][0]) / 2
            for j in range(seg):
                d = (j + 0.5) * 360 / seg
                d = d - 360 if d > 180 else d
                if keep is None or keep(d, zc):
                    quads.append((i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j))
        return self.solid(surf(off), surf(-0.01), quads, mat, at, r)

    def solid(self, outer, inner, quads, mat, at=(0, 0, 0), r=(0, 0, 0)):
        """Outer surface + rim down to the inner surface along every open edge."""
        if not quads:
            return self
        cnt, edges = len(outer), {}
        for q in quads:
            for i in range(len(q)):
                edges[(q[i], q[(i + 1) % len(q)])] = True
        used = sorted({i for q in quads for i in q})
        ix = {o: k for k, o in enumerate(used)}
        self.add(outer[used], [tuple(ix[i] for i in q) for q in quads], mat, at, r)
        rim = [(b, a, a + cnt, b + cnt) for (a, b) in edges if (b, a) not in edges]
        if rim:
            both = np.concatenate([outer, inner])
            used = sorted({i for q in rim for i in q})
            ix = {o: k for k, o in enumerate(used)}
            self.add(both[used], [tuple(ix[i] for i in q) for q in rim], mat, at, r)
        return self

    # ---- to Blender
    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        if not self.v:
            return me
        v, n = np.concatenate(self.v), np.concatenate(self.n)
        me.from_pydata(v.tolist(), [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        me.normals_split_custom_set_from_vertices(n.tolist())
        me.update()
        return me

    def obj(self, name, parent=None, at=(0, 0, 0)):
        o = bpy.data.objects.new(name, self.mesh(name))
        bpy.context.collection.objects.link(o)
        o.parent = parent
        o.location = at
        return o


def resample(prof, k):
    P = np.array([(tuple(p) + (0, 0))[:5] for p in prof], float)
    z = np.linspace(P[0, 0], P[-1, 0], k)
    return [tuple([zz] + [float(np.interp(zz, P[:, 0], P[:, c])) for c in range(1, 5)]) for zz in z]


_cache = {}


def sphere(seg):
    if ("s", seg) not in _cache:
        rows, v, f = seg // 2, [(0, 0, -1)], []
        for i in range(1, rows):
            p = -math.pi / 2 + math.pi * i / rows
            v += [(math.cos(p) * math.cos(2 * math.pi * j / seg), math.cos(p) * math.sin(2 * math.pi * j / seg), math.sin(p))
                  for j in range(seg)]
        v.append((0, 0, 1))
        for j in range(seg):
            k = (j + 1) % seg
            f.append((0, 1 + k, 1 + j))
            for i in range(rows - 2):
                a, b = 1 + i * seg, 1 + (i + 1) * seg
                f.append((a + j, a + k, b + k, b + j))
            a = 1 + (rows - 2) * seg
            f.append((a + j, a + k, len(v) - 1))
        _cache[("s", seg)] = (np.array(v, float), f)
    v, f = _cache[("s", seg)]
    return v.copy(), f


def rounded_box(size, rad, seg=3):
    key = (tuple(round(s, 4) for s in size), round(rad, 4), seg)
    if key in _cache:
        v, f = _cache[key]
        return v.copy(), f
    h = np.array(size, float) / 2
    rad = min(rad, float(h.min()) * 0.98)
    def axis(a):
        e = [h[a] - rad + rad * math.tan(math.pi / 4 * i / seg) for i in range(seg + 1)]
        return [-x for x in reversed(e)] + e
    pts, faces, index = [], [], {}
    def vid(p):
        k = tuple(np.round(p, 6))
        if k not in index:
            index[k] = len(pts)
            pts.append(p)
        return index[k]
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        ub, uc = axis(b), axis(c)
        for s in (-1, 1):
            grid = []
            for x in ub:
                row = []
                for y in uc:
                    p = np.zeros(3)
                    p[a], p[b], p[c] = s * h[a], x, y
                    row.append(vid(p))
                grid.append(row)
            for i in range(len(ub) - 1):
                for j in range(len(uc) - 1):
                    q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
                    if len(set(q)) == 4:
                        faces.append(q if s > 0 else q[::-1])
    P = np.array(pts)
    inner = np.clip(P, -(h - rad), h - rad)
    d = P - inner
    v = inner + rad * d / np.linalg.norm(d, axis=1)[:, None]
    _cache[key] = (v, faces)
    return v.copy(), faces


# ---- materials
_mats = {}


def mat(rgb, kind="plastic", rgb2=None, scale=1.0, glow=0.0):
    """Material by surface: skin, cloth, knit, denim, stripes, plaid, leather, plastic, metal, hair, glass, wood, glow."""
    rgb = tuple(round(float(c), 3) for c in rgb[:3])
    rgb2 = tuple(round(float(c), 3) for c in rgb2[:3]) if rgb2 else None
    if kind in ("stripes", "plaid") and not rgb2:
        rgb2 = tuple(c * 0.4 for c in rgb)
    key = (rgb, kind, rgb2, scale, glow)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f"g_{kind}_{len(_mats)}")
    _mats[key] = m
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb + (1,)
    rough = {"skin": 0.55, "cloth": 0.9, "knit": 0.95, "denim": 0.9, "stripes": 0.9, "plaid": 0.9, "leather": 0.38, "metal": 0.25,
             "hair": 0.5, "brick": 0.85, "shingle": 0.8, "siding": 0.7, "glass": 0.05, "wood": 0.55, "plastic": 0.35}.get(kind, 0.5)
    b.inputs["Roughness"].default_value = rough
    if kind == "metal":
        b.inputs["Metallic"].default_value = 0.9
    if kind == "glass":
        b.inputs["Alpha"].default_value = 0.22
    if kind == "plastic":
        b.inputs["Coat Weight"].default_value = 0.2
    if glow:
        b.inputs["Emission Color"].default_value = rgb + (1,)
        b.inputs["Emission Strength"].default_value = glow
        if hasattr(m.cycles, "emission_sampling"):
            m.cycles.emission_sampling = "NONE"
    if kind in ("brick", "shingle"):   # real courses on walls (x+y, z) and roofs
        tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        com, add = nt.nodes.new("ShaderNodeCombineXYZ"), nt.nodes.new("ShaderNodeMath")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        nt.links.new(sep.outputs[0], add.inputs[0])
        nt.links.new(sep.outputs[1], add.inputs[1])
        nt.links.new((sep.outputs[0] if kind == "shingle" else add.outputs[0]), com.inputs[0])
        nt.links.new(sep.outputs[2], com.inputs[1])
        t = nt.nodes.new("ShaderNodeTexBrick")
        t.inputs["Color1"].default_value = tuple(c * 0.8 for c in rgb) + (1,)
        t.inputs["Color2"].default_value = tuple(min(1, c * 1.2) for c in rgb) + (1,)
        t.inputs["Mortar"].default_value = tuple(c * 0.45 for c in rgb) + (1,) if kind == "shingle" else tuple(0.5 * c + 0.22 for c in rgb) + (1,)
        t.inputs["Scale"].default_value = 1 / scale
        t.inputs["Brick Width"].default_value = 0.95 if kind == "brick" else 1.0
        t.inputs["Row Height"].default_value = 0.33 if kind == "brick" else 0.7
        t.inputs["Mortar Size"].default_value = 0.03 if kind == "brick" else 0.025
        nt.links.new(com.outputs[0], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if kind in ("cloth", "knit", "denim", "stripes", "plaid", "wood", "hair"):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        def math_(op, a, c=0.0):
            x = nt.nodes.new("ShaderNodeMath")
            x.operation = op
            nt.links.new(a, x.inputs[0])
            if hasattr(c, "links"):
                nt.links.new(c, x.inputs[1])
            else:
                x.inputs[1].default_value = c
            return x.outputs[0]
        def mix(fac, c1, c2):
            x = nt.nodes.new("ShaderNodeMix")
            x.data_type = "RGBA"
            if hasattr(fac, "links"):
                nt.links.new(fac, x.inputs[0])
            else:
                x.inputs[0].default_value = fac
            for sock, c in ((x.inputs[6], c1), (x.inputs[7], c2)):
                if hasattr(c, "links"):
                    nt.links.new(c, sock)
                else:
                    sock.default_value = tuple(c) + (1,)
            return x.outputs[2]
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Detail"].default_value = 1
        noise.inputs["Scale"].default_value = {"denim": 26, "wood": 1.2, "hair": 2.5}.get(kind, 3) / scale
        src = tc.outputs["Object"]
        if kind in ("wood", "hair"):  # long grain
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (1, 8, 8) if kind == "wood" else (5, 5, 1)
            nt.links.new(src, mp.inputs["Vector"])
            src = mp.outputs["Vector"]
        nt.links.new(src, noise.inputs["Vector"])
        base = rgb
        if kind == "stripes":
            base = mix(math_("GREATER_THAN", math_("FRACT", math_("MULTIPLY", sep.outputs[2], 2.4 / scale)), 0.5), rgb, rgb2)
        elif kind == "plaid":
            sx = math_("GREATER_THAN", math_("FRACT", math_("MULTIPLY", sep.outputs[0], 1.9 / scale)), 0.55)
            sz = math_("GREATER_THAN", math_("FRACT", math_("MULTIPLY", sep.outputs[2], 1.9 / scale)), 0.55)
            base = mix(math_("MULTIPLY", math_("ADD", sx, sz), 0.5), rgb, rgb2 or tuple(c * 0.4 for c in rgb))
        lo, hi = {"denim": (0.86, 1.12), "wood": (0.72, 1.12), "hair": (0.75, 1.25)}.get(kind, (0.9, 1.06))
        shade = nt.nodes.new("ShaderNodeMapRange")
        shade.inputs["From Min"].default_value, shade.inputs["From Max"].default_value = 0.3, 0.7
        shade.inputs["To Min"].default_value, shade.inputs["To Max"].default_value = lo, hi
        nt.links.new(noise.outputs[0], shade.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeVectorMath")
        mul.operation = "SCALE"
        if hasattr(base, "links"):
            nt.links.new(base, mul.inputs[0])
        else:
            mul.inputs[0].default_value = base
        nt.links.new(shade.outputs[0], mul.inputs["Scale"])
        nt.links.new(mul.outputs[0], b.inputs["Base Color"])
        if kind == "knit":  # ribbed bump
            rib = math_("SINE", math_("MULTIPLY", sep.outputs[0], 55 / scale))
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.35
            bump.inputs["Distance"].default_value = 0.03
            nt.links.new(rib, bump.inputs["Height"])
            nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m
