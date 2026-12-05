"""Gera models/treinador-rcp-dea.glb: manequim de RCP, DEA, pás, cabo e mãos do socorrista.

Diferente de um gerador "uma malha = uma cor", aqui cada nó (peça) pode ter
vários materiais (primitivas glTF), e as peças podem ser orientadas sobre a
superfície do tórax (as pás seguem a curvatura do manequim).

Unidades em metros, eixo Y para cima. Paciente deitado de costas, cabeça em -Z.
Lado direito do paciente = -X (pá 1); lado esquerdo = +X (pá 2, socorrista e DEA).

Uso:  python3 make_glb.py ../models/treinador-rcp-dea.glb
"""
import json, math, struct, sys
import numpy as np

# ---------------------------------------------------------------- geometria

def align_y(d):
    """Matriz de rotação que leva o eixo +Y até a direção d (Rodrigues)."""
    d = np.asarray(d, float); d = d / np.linalg.norm(d)
    y = np.array([0.0, 1.0, 0.0]); v = np.cross(y, d); c = float(np.dot(y, d))
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k * (1 / (1 + c))

def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

def place(geom, R=None, t=(0, 0, 0)):
    P, N, I = geom
    if R is not None:
        P = P @ R.T; N = N @ R.T
    return (P + np.asarray(t)).astype('f4'), N.astype('f4'), I

def ellipsoid(r, center, su=22, sv=12):
    rx, ry, rz = r; P, N, I = [], [], []
    for j in range(sv + 1):
        v = math.pi * j / sv
        for i in range(su + 1):
            u = 2 * math.pi * i / su
            n = np.array([math.sin(v) * math.cos(u), math.cos(v), math.sin(v) * math.sin(u)])
            P.append(n * r)
            g = n / np.array(r); N.append(g / np.linalg.norm(g))
    for j in range(sv):
        for i in range(su):
            a = j * (su + 1) + i; b = a + su + 1
            I += [a, a + 1, b, b, a + 1, b + 1]
    return place((np.array(P), np.array(N), np.array(I, 'u4')), t=center)

def cylinder(r, h, seg=18, caps=True):
    """Cilindro em Y, centrado na origem."""
    P, N, I = [], [], []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg; c, s = math.cos(a), math.sin(a)
        P += [[r * c, -h / 2, r * s], [r * c, h / 2, r * s]]; N += [[c, 0, s], [c, 0, s]]
    for i in range(seg):
        a, b = 2 * i, 2 * i + 2
        I += [a, a + 1, b, b, a + 1, b + 1]
    if caps:
        for yy, ny in ((h / 2, 1), (-h / 2, -1)):
            base = len(P); P.append([0, yy, 0]); N.append([0, ny, 0])
            for i in range(seg + 1):
                a = 2 * math.pi * i / seg
                P.append([r * math.cos(a), yy, r * math.sin(a)]); N.append([0, ny, 0])
            for i in range(seg):
                I += [base, base + i + 2, base + i + 1] if ny > 0 else [base, base + i + 1, base + i + 2]
    return np.array(P, float), np.array(N, float), np.array(I, 'u4')

def cyl_between(p0, p1, r, seg=14, caps=True):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    return place(cylinder(r, float(np.linalg.norm(d)), seg, caps), align_y(d), (p0 + p1) / 2)

def box(size, R=None, center=(0, 0, 0)):
    sx, sy, sz = [s / 2 for s in size]; e = np.array([sx, sy, sz])
    faces = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 1, 0), (0, 0, -1)),
             ((0, 1, 0), (0, 0, 1), (1, 0, 0)), ((0, -1, 0), (0, 0, -1), (1, 0, 0)),
             ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (-1, 0, 0), (0, 1, 0))]
    P, N, I = [], [], []
    for n, u, v in faces:
        n, u, v = map(np.array, (n, u, v)); b = len(P)
        for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            P.append((n + du * u + dv * v) * e); N.append(n)
        I += [b, b + 1, b + 2, b, b + 2, b + 3] if np.dot(np.cross(u, v), n) > 0 else [b, b + 2, b + 1, b, b + 3, b + 2]
    return place((np.array(P, float), np.array(N, float), np.array(I, 'u4')), R, center)

def tube(points, r, seg=10):
    """Cabo: cilindros entre pontos + esferas nas juntas (sem frestas)."""
    out = [cyl_between(a, b, r, seg, caps=False) for a, b in zip(points, points[1:])]
    out += [ellipsoid((r, r, r), p, 8, 4) for p in points]
    return merge(out)

def merge(parts):
    P, N, I, off = [], [], [], 0
    for p, n, i in parts:
        P.append(p); N.append(n); I.append(i + off); off += len(p)
    return np.concatenate(P), np.concatenate(N), np.concatenate(I)

# ---------------------------------------------------------------- manequim
TORSO_C, TORSO_R = np.array([0, 0.10, 0.0]), np.array([0.19, 0.10, 0.28])

def chest(x, z, lift=0.0):
    """Ponto e normal na superfície do tórax (elipsoide) em (x, z)."""
    k = 1 - (x / TORSO_R[0]) ** 2 - (z / TORSO_R[2]) ** 2
    y = TORSO_C[1] + TORSO_R[1] * math.sqrt(max(k, 0))
    p = np.array([x, y, z]); g = (p - TORSO_C) / TORSO_R ** 2; n = g / np.linalg.norm(g)
    return p + n * lift, n

MAT = {  # nome: (cor sRGB, metal, rugosidade)
    "Pele":      ((0.93, 0.80, 0.68), 0.0, 0.62),
    "PeleMaos":  ((0.76, 0.53, 0.38), 0.0, 0.58),
    "Manga":     ((0.13, 0.33, 0.62), 0.0, 0.80),
    "Luva":      ((0.36, 0.48, 0.86), 0.0, 0.45),
    "DEA":       ((0.10, 0.62, 0.42), 0.0, 0.40),
    "Painel":    ((0.16, 0.18, 0.20), 0.0, 0.50),
    "Tela":      ((0.05, 0.12, 0.14), 0.2, 0.15),
    "Choque":    ((0.98, 0.45, 0.05), 0.0, 0.35),
    "Liga":      ((0.95, 0.95, 0.95), 0.0, 0.35),
    "Pa":        ((0.97, 0.97, 0.95), 0.0, 0.70),
    "PaIcone":   ((0.86, 0.17, 0.22), 0.0, 0.60),
    "Cabo":      ((0.14, 0.15, 0.17), 0.1, 0.45),
}

PARTS = []  # (nome do nó, [(material, geometria)])

torso = [ellipsoid(TORSO_R, TORSO_C),
         ellipsoid((0.17, 0.085, 0.10), (0, 0.095, -0.21)),               # ombros
         cyl_between((0, 0.10, -0.29), (0, 0.11, -0.35), 0.055),           # pescoço
         ellipsoid((0.085, 0.10, 0.105), (0, 0.11, -0.43)),                # cabeça
         ellipsoid((0.016, 0.022, 0.018), (0, 0.205, -0.455), 12, 8)]       # nariz
for sx in (-1, 1):
    torso.append(ellipsoid((0.048, 0.045, 0.15), (sx * 0.215, 0.05, -0.10)))   # braços
PARTS.append(("Manequim", [("Pele", merge(torso))]))

# DEA ao lado esquerdo do paciente, próximo à cabeça
D = np.array([0.40, 0.0, -0.28])
dea = [("DEA", merge([box((0.24, 0.07, 0.28), center=D + (0, 0.035, 0)),
                      box((0.05, 0.03, 0.16), center=D + (0.10, 0.08, 0))])),       # alça
       ("Painel", box((0.20, 0.006, 0.20), center=D + (-0.01, 0.072, 0))),
       ("Tela", box((0.075, 0.004, 0.10), center=D + (0.02, 0.076, -0.04))),
       ("Choque", place(cylinder(0.022, 0.012), t=D + (-0.05, 0.078, 0.05))),
       ("Liga", place(cylinder(0.014, 0.012), t=D + (0.04, 0.078, 0.06)))]
PARTS.append(("DEA", dea))

def pad(x, z, spin):
    p, n = chest(x, z, 0.004)
    R = align_y(n) @ rot_y(spin)
    return [("Pa", box((0.12, 0.006, 0.085), R, p)),
            ("PaIcone", box((0.045, 0.002, 0.03), R, p + n * 0.004))], p, n

pa1, P1, N1 = pad(-0.085, -0.155, 0.15)          # abaixo da clavícula direita
pa2, P2, N2 = pad(0.150, 0.060, 1.35)            # lateral esquerda, abaixo da axila
PARTS.append(("Pa1", pa1))
PARTS.append(("Pa2", pa2))

port = D + (-0.12, 0.035, -0.02)
cable = merge([
    tube([P1 + N1 * 0.01, (-0.05, 0.215, -0.30), (0.12, 0.14, -0.37), (0.24, 0.035, -0.33), port - (0.02, 0, 0.02)], 0.0045),
    tube([P2 + N2 * 0.01, (0.23, 0.10, 0.02), (0.27, 0.025, -0.14), port - (0.02, 0, 0.02)], 0.0045),
    box((0.035, 0.025, 0.04), center=port - (0.005, 0, 0.02)),
])
PARTS.append(("Cabo", [("Cabo", cable)]))

# mãos sobrepostas na metade inferior do esterno; socorrista ajoelhado do lado +X
H, _ = chest(0.0, -0.055)
hands = merge([ellipsoid((0.045, 0.016, 0.058), H + (0, 0.017, 0)),
               ellipsoid((0.044, 0.016, 0.056), H + (0.003, 0.040, 0.004)),
               ellipsoid((0.020, 0.012, 0.022), H + (-0.040, 0.030, -0.012), 12, 8)])   # polegar
wrist = H + (0.030, 0.045, 0.0)
elbow = H + (0.075, 0.27, 0.0)
arms = merge([cyl_between(wrist, elbow, 0.026), cyl_between(wrist + (0, 0, 0.012), elbow + (0, 0, 0.03), 0.024)])
sleeve = merge([cyl_between(elbow - (0.012, 0.06, 0), elbow + (0.01, 0.05, 0), 0.034)])
PARTS.append(("Maos", [("Luva", hands), ("PeleMaos", arms), ("Manga", sleeve)]))

# ---------------------------------------------------------------- escrita glTF
def lin(c):
    return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]

buf = bytearray(); views, accs, meshes, nodes = [], [], [], []
mat_names = list(MAT); mats = [{"name": "M_" + k, "pbrMetallicRoughness": {
    "baseColorFactor": lin(MAT[k][0]) + [1.0], "metallicFactor": MAT[k][1], "roughnessFactor": MAT[k][2]}}
    for k in mat_names]

def view(data, target):
    while len(buf) % 4: buf.append(0)
    views.append({"buffer": 0, "byteOffset": len(buf), "byteLength": len(data), "target": target})
    buf.extend(data); return len(views) - 1

def acc(**kw):
    accs.append(kw); return len(accs) - 1

tri = 0
for name, prims in PARTS:
    allP = np.concatenate([g[0] for _, g in prims]); c = (allP.min(0) + allP.max(0)) / 2
    gl_prims = []
    for mname, (P, N, I) in prims:
        assert len(P) < 65535, (name, len(P))
        P = (P - c).astype('f4'); N = N.astype('f4'); tri += len(I) // 3
        a_p = acc(bufferView=view(P.tobytes(), 34962), componentType=5126, count=len(P), type="VEC3",
                  min=P.min(0).tolist(), max=P.max(0).tolist())
        a_n = acc(bufferView=view(N.tobytes(), 34962), componentType=5126, count=len(N), type="VEC3")
        a_i = acc(bufferView=view(I.astype('u2').tobytes(), 34963), componentType=5123, count=len(I), type="SCALAR")
        gl_prims.append({"attributes": {"POSITION": a_p, "NORMAL": a_n}, "indices": a_i, "material": mat_names.index(mname)})
    meshes.append({"name": "Mesh_" + name, "primitives": gl_prims})
    nodes.append({"name": name, "mesh": len(meshes) - 1, "translation": [round(float(v), 5) for v in c]})

nodes.append({"name": "CenaRCP", "children": list(range(len(PARTS)))})
while len(buf) % 4: buf.append(0)
gltf = {"asset": {"version": "2.0", "generator": "make_glb.py (WebAR RCP + DEA)"},
        "scene": 0, "scenes": [{"nodes": [len(nodes) - 1]}], "nodes": nodes, "meshes": meshes,
        "materials": mats, "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(buf)}]}
js = json.dumps(gltf, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
open(sys.argv[1], 'wb').write(out)
print(f"{sys.argv[1]}: {len(out) / 1024:.1f} KB, {tri} triângulos, {len(PARTS)} peças, {len(mats)} materiais")
