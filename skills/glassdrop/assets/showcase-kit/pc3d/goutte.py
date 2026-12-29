"""Goutte de verre fumé, à la forme exacte du creux de la lettre (titre.json), posée sur du papier blanc dans la lettre noire.
Rarement utile : SITE['verre'] nuance déjà la goutte livrée. À refaire pour une autre forme de lettre ou une autre matière. Il faut « pip install bpy ».
usage : python goutte.py <hauteur px> <échantillons> <sortie.png> [densité] [teinte]"""
import bpy, json, math, os, re, sys
from mathutils import Vector
H, N, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
# teintes du verre : la masse (absorption), la table lumineuse en dessous (du plus clair au plus sombre), l'ambiance. « fume » : celle du kit
g_ = lambda v: (v, v * 1.005, v * 1.02, 1)
TEINTES = {'fume': dict(masse=(.30, .305, .32, 1), table=[g_(1.0), g_(.62), g_(.20), g_(.055), g_(.010)], ciel=g_(1.0)),
           'cristal': dict(masse=(.62, .63, .65, 1), table=[g_(1.0), g_(.80), g_(.40), g_(.14), g_(.03)], ciel=g_(1.0)),
           'nuit': dict(masse=(.16, .165, .175, 1), table=[g_(.85), g_(.40), g_(.10), g_(.026), g_(.005)], ciel=g_(1.0)),
           'petrole': dict(masse=(.012, .43, .66, 1), table=[(.42, .96, 1.0, 1), (.10, .62, .80, 1), (.006, .27, .42, 1), (.001, .115, .205, 1), (.0005, .022, .046, 1)], ciel=(.75, .86, 1, 1))}
TEINTE = TEINTES[sys.argv[5] if len(sys.argv) > 5 else 'fume']
c = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../titre.json')))['creux']
def contour(d, n=14):   # quadratiques -> points, centrés, demi-hauteur = 1
    j = re.findall(r'[MQLZ]|-?[\d.]+', d); p, cur, i = [], None, 0
    while i < len(j):
        o = j[i]; i += 1
        if o == 'M': cur = (float(j[i]), float(j[i + 1])); i += 2; p.append(cur)
        elif o == 'Q' or o not in 'MLZ':
            if o != 'Q': i -= 1
            q = [float(x) for x in j[i:i + 4]]; i += 4
            for t in range(1, n + 1): t /= n; p.append(tuple((1 - t) ** 2 * cur[k] + 2 * t * (1 - t) * q[k] + t * t * q[2 + k] for k in (0, 1)))
            cur = (q[2], q[3])
    r = [((x - c['cx']) / c['ry'], -(y - c['cy']) / c['ry']) for x, y in p]
    return [q for q, s in zip(r, r[1:] + r[:1]) if math.hypot(q[0] - s[0], q[1] - s[1]) > 1e-5]
P = contour(c['d']); n = len(P)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def objet(nom, v, f, mat):
    m = bpy.data.meshes.new(nom); m.from_pydata(v, [], f); m.update(); m.materials.append(mat); o = bpy.data.objects.new(nom, m); sc.collection.objects.link(o)
    for p in m.polygons: p.use_smooth = True
    return o
def simple(nom, col, rug):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rug; return m
# verre : réfraction + absorption dans la masse (c'est l'épaisseur qui fonce la couleur, comme du vrai verre teinté)
v = bpy.data.materials.new('verre'); v.use_nodes = True; t = v.node_tree; t.nodes.clear(); s = t.nodes.new('ShaderNodeOutputMaterial'); g = t.nodes.new('ShaderNodeBsdfGlass'); g.inputs['IOR'].default_value = 1.42; g.inputs['Roughness'].default_value = 0.
a = t.nodes.new('ShaderNodeVolumeAbsorption'); a.inputs['Color'].default_value = TEINTE['masse']; a.inputs['Density'].default_value = float(sys.argv[4]) if len(sys.argv) > 4 else .35
t.links.new(g.outputs[0], s.inputs['Surface']); t.links.new(a.outputs[0], s.inputs['Volume'])
HT, HB = .62, .13; M = 34; prof = [(math.cos(q) ** .92 if math.cos(q) > 0 else 0, HB + HT * math.sin(q)) for q in (math.pi / 2 * i / M for i in range(M))]
bas = [(1 - .10 * (1 - math.cos(math.pi / 2 * i / 7)), HB * (1 - math.sin(math.pi / 2 * i / 7)) + .012) for i in range(7, 0, -1)]
an = bas + prof; vs = [(x * k, y * k, z) for k, z in an for x, y in P] + [(0, 0, HB + HT), (0, 0, .012)]; fs = []
for i in range(len(an) - 1):
    for k in range(n): q, w = i * n + k, i * n + (k + 1) % n; fs.append((q, w, w + n, q + n))
d = (len(an) - 1) * n; fs += [(d + k, d + (k + 1) % n, len(vs) - 2) for k in range(n)] + [((k + 1) % n, k, len(vs) - 1) for k in range(n)]
o = objet('goutte', vs, fs, v)
bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
# sous le verre : une table lumineuse, claire en bas à droite (là où la lumière se concentre), presque nuit en haut à gauche
def emission(nom, f):
    m = bpy.data.materials.new(nom); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); e = t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], o.inputs['Surface']); f(t, e); return m
def table(t, e):
    co = t.nodes.new('ShaderNodeNewGeometry'); d = t.nodes.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'; d.inputs[1].default_value = (.12, -.58, 0); t.links.new(co.outputs['Position'], d.inputs[0])
    m = t.nodes.new('ShaderNodeMapRange'); m.inputs['From Min'].default_value = 0; m.inputs['From Max'].default_value = 1.42; t.links.new(d.outputs['Value'], m.inputs['Value'])
    r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'B_SPLINE'; c = r.color_ramp.elements; c[0].position = 0; c[0].color = TEINTE['table'][0]; c[1].position = 1; c[1].color = TEINTE['table'][4]
    for x, k in ((.16, TEINTE['table'][1]), (.38, TEINTE['table'][2]), (.62, TEINTE['table'][3])): q = c.new(x); q.color = k
    t.links.new(m.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], e.inputs['Color']); e.inputs['Strength'].default_value = 1.0
objet('table', [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [(0, 1, 2, 3)], emission('table', table))
def boite(pos, vers, lx, ly, force, flou=.35):
    """boîte à lumière aux bords fondus : seuls ses reflets se voient"""
    def f(t, e):
        co = t.nodes.new('ShaderNodeTexCoord'); x = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(co.outputs['Generated'], x.inputs[0]); prod = None
        for axe in (0, 1):
            a = t.nodes.new('ShaderNodeMath'); a.operation = 'PINGPONG'; a.inputs[1].default_value = .5; t.links.new(x.outputs[axe], a.inputs[0])
            m = t.nodes.new('ShaderNodeMapRange'); m.interpolation_type = 'SMOOTHERSTEP'; m.inputs['From Max'].default_value = flou; t.links.new(a.outputs[0], m.inputs['Value'])
            if prod is None: prod = m
            else: q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; t.links.new(prod.outputs[0], q.inputs[0]); t.links.new(m.outputs[0], q.inputs[1]); prod = q
        q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = force; t.links.new(prod.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], e.inputs['Strength'])
    o = objet('boite', [(-lx / 2, -ly / 2, 0), (lx / 2, -ly / 2, 0), (lx / 2, ly / 2, 0), (-lx / 2, ly / 2, 0)], [(0, 1, 2, 3)], emission('boite', f))
    o.location = pos; o.rotation_euler = (Vector(vers) - Vector(pos)).to_track_quat('Z', 'Y').to_euler(); o.visible_camera = False; o.visible_transmission = False; o.visible_diffuse = False
# la lettre : un anneau noir épais autour de la goutte
z = .16; e = 1.004; ex = [(x * 1.62, y * 1.62) for x, y in P]; vv = [(x * e, y * e, h) for h in (0, z) for x, y in P] + [(x, y, h) for h in (0, z) for x, y in ex]; ff = []
for k in range(n): q = (k + 1) % n; ff += [(k, q, n + q, n + k), (2 * n + k, 3 * n + k, 3 * n + q, 2 * n + q), (n + k, n + q, 3 * n + q, 3 * n + k)]
objet('lettre', vv, ff, simple('encre', (.012, .012, .013), .5))
boite((-4.6, 6.4, 2.7), (0, 0, .3), 11, 4.6, 22, .42); boite((6.2, -3.2, 1.7), (0, 0, .3), 8, 1.5, 7, .4)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = TEINTE['ciel']; w.node_tree.nodes['Background'].inputs[1].default_value = .10
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.sensor_fit = 'VERTICAL'; cam.ortho_scale = 2.0; q = bpy.data.objects.new('c', cam); q.location = (0, 0, 8); sc.collection.objects.link(q); sc.camera = q
r = sc.render; r.engine = 'CYCLES'; k = sc.cycles; k.device = 'CPU'; k.samples = N; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 16; k.transmission_bounces = 14; k.caustics_refractive = True; k.caustics_reflective = True; k.blur_glossy = .3; k.sample_clamp_indirect = 8
r.resolution_x, r.resolution_y = round(H * c['rx'] / c['ry']), H; r.filepath = OUT; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; sc.view_settings.view_transform = 'Standard'
bpy.ops.render.render(write_still=True); print('TAILLE', r.resolution_x, r.resolution_y, n)
