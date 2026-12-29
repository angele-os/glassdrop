"""Rendus du PC par Blender. Blender en module Python : « pip install bpy » (Python 3.11 ou celui que demande la version). usage : python scene.py plan.json
plan : {lampes: [...], monde: v, px: [l, h], n: échantillons, expo: v, vues: [{cam: [x,y,z], cible: [x,y,z], fov_h: degrés, capot: degrés, ecran: [r,v,b]|null, sortie}], mode}"""
import bpy, json, math, sys, os
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
from mathutils import Vector, Matrix
import modele as M
P = json.load(open(sys.argv[1])); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
ALB = {M.BLANC: (.80, .80, .805), M.NOIR: (.022, .022, .023), M.TOUCHE: (.018, .018, .019), M.CADRE: (.016, .016, .017), M.DALLE: (.003, .003, .0033), M.SOMBRE: (.035, .035, .037), M.GOMME: (.012, .012, .012)}
RUG = {M.BLANC: .36, M.NOIR: .45, M.TOUCHE: .44, M.CADRE: .42, M.DALLE: .045, M.SOMBRE: .42, M.GOMME: .8}
VERNIS = {M.BLANC: (.35, .16)}
CARTE = P.get('mode') == 'carte'   # carte de lumière : tout ce que voit l'appareil est blanc et mat, mais la lumière rebondit sur les vraies matières
img = bpy.data.images.load(f'{ICI}/dessus.png'); img.colorspace_settings.name = 'Non-Color'
def mat(k):
    m = bpy.data.materials.new(str(k)); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = RUG[k]; b.inputs['Base Color'].default_value = (*ALB[k], 1); b.inputs['Specular IOR Level'].default_value = .5
    if k in VERNIS: b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value = VERNIS[k]
    if k in (M.BLANC, M.TOUCHE):   # gravures et traits, projetés depuis le dessus
        g = t.nodes.new('ShaderNodeNewGeometry'); s = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Position'], s.inputs[0]); c = t.nodes.new('ShaderNodeCombineXYZ')
        for i, (o, d) in enumerate(((200, 400), (135, 270))): a = t.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = 1 / d; a.inputs[2].default_value = o / d; t.links.new(s.outputs[i], a.inputs[0]); t.links.new(a.outputs[0], c.inputs[i])
        im = t.nodes.new('ShaderNodeTexImage'); im.image = img; im.extension = 'CLIP'; t.links.new(c.outputs[0], im.inputs[0]); x = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(im.outputs[0], x.inputs[0]); mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        ou = t.nodes.new('ShaderNodeMath'); ou.operation = 'COMPARE'; ou.inputs[1].default_value = 17.5 if k == M.BLANC else 18.6; ou.inputs[2].default_value = .2 if k == M.BLANC else .8; t.links.new(s.outputs[2], ou.inputs[0]); fa = t.nodes.new('ShaderNodeMath'); fa.operation = 'MULTIPLY'; t.links.new(ou.outputs[0], fa.inputs[0]); t.links.new(x.outputs[0 if k == M.TOUCHE else 1], fa.inputs[1]); t.links.new(fa.outputs[0], mx.inputs['Factor']); mx.inputs['A'].default_value = (*ALB[k], 1); mx.inputs['B'].default_value = (.62, .62, .63, 1) if k == M.TOUCHE else (.20, .20, .21, 1); t.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    if CARTE:
        o = t.nodes['Material Output']; lp = t.nodes.new('ShaderNodeLightPath'); d = t.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.8, .8, .8, 1); q = t.nodes.new('ShaderNodeMixShader'); t.links.new(lp.outputs['Is Camera Ray'], q.inputs[0]); t.links.new(b.outputs[0], q.inputs[1]); t.links.new(d.outputs[0], q.inputs[2]); t.links.new(q.outputs[0], o.inputs[0])
    return m
MATS = {k: mat(k) for k in ALB}; capot = bpy.data.objects.new('capot', None); sc.collection.objects.link(capot)
def contour(w, d, r, n):
    r = max(r, .02); return [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)) for i in range(n + 1)]
def normales(pr):
    """normale (dehors, haut) au début et à la fin de chaque bande du profil ; lissée quand l'angle est doux"""
    s = []
    for (i0, z0), (i1, z1) in zip(pr, pr[1:]): l = math.hypot(z1 - z0, i1 - i0); s.append(((z1 - z0) / l, (i1 - i0) / l))
    s = [(0., -1.)] + s + [(0., 1.)]; doux = lambda a, b: a[0] * b[0] + a[1] * b[1] > .64
    def moy(a, b): x, y = a[0] + b[0], a[1] + b[1]; l = math.hypot(x, y); return x / l, y / l
    r = []
    for k in range(1, len(s) - 1):
        d = (s[0] if k == 1 else moy(s[k - 1], s[k])) if doux(s[k - 1], s[k]) else s[k]; f = (s[-1] if k == len(s) - 2 else moy(s[k], s[k + 1])) if doux(s[k], s[k + 1]) else s[k]; r.append((d, f))
    return r
def bloc(b):
    v, f, n = [], [], 4 * (b['n'] + 1)
    for i, z in b['p']: v += [(x + b['x'], y + b['y'], z) for x, y in contour(b['w'] - 2 * i, b['d'] - 2 * i, b['r'] - i, b['n'])]
    for a in range(len(b['p']) - 1): f += [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for i in range(n)]
    f += [tuple(range(n))[::-1], tuple(range(len(v) - n, len(v)))]
    me = bpy.data.meshes.new('b'); me.from_pydata(v, [], f); me.update(); me.materials.append(MATS[b['m']])
    for p in me.polygons: p.use_smooth = True
    pr = b['p']; bd = normales(pr); th = [math.radians(a0 + 90 * i / b['n']) for a0 in (0, 90, 180, 270) for i in range(b['n'] + 1)]; nl = []; nb = len(pr) - 1
    for a in range(nb):
        for i in range(n):
            q = (i + 1) % n
            for k, e in ((i, 0), (q, 0), (q, 1), (i, 1)): o_, u_ = bd[a][e]; nl.append((o_ * math.cos(th[k]), o_ * math.sin(th[k]), u_))
    nl += [(0, 0, -1)] * n + [(0, 0, 1)] * n; me.normals_split_custom_set(nl); o = bpy.data.objects.new('b', me); sc.collection.objects.link(o)
    if b['g']: o.parent = capot
    return o
objs = [bloc(b) for b in M.BLOCS]
for x, y, w, h, *_ in M.TOUCHES: objs.append(bloc(dict(m=M.TOUCHE, g=0, w=w, d=h, r=1.7, n=4, x=x, y=y, p=[(a, b + M.HAUT_PLAT) for a, b in M.PROFIL_TOUCHE])))
# l'écran allumé : une plaque lumineuse juste devant la dalle
me = bpy.data.meshes.new('ecran'); a, b, y0, y1 = -M.DALLE_W / 2, M.DALLE_W / 2, M.DALLE_Y, M.DALLE_Y + M.DALLE_H; me.from_pydata([(a, y0, -.16), (a, y1, -.16), (b, y1, -.16), (b, y0, -.16)], [], [(0, 1, 2, 3)]); ecran = bpy.data.objects.new('ecran', me); sc.collection.objects.link(ecran); ecran.parent = capot
u_ = me.uv_layers.new()
for l_, c_ in zip(u_.data, ((1, 0), (1, 1), (0, 1), (0, 0))): l_.uv = c_
me_ = bpy.data.materials.new('ecran'); me_.use_nodes = True; t = me_.node_tree; t.nodes.clear(); so = t.nodes.new('ShaderNodeOutputMaterial'); em = t.nodes.new('ShaderNodeEmission'); t.links.new(em.outputs[0], so.inputs[0]); me.materials.append(me_); ti = t.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(f'{ICI}/../captures/pc-demarrage.webp')
# sol
ms = bpy.data.materials.new('sol'); ms.use_nodes = True; q = ms.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (*[P.get('sol', .03)] * 3, 1); q.inputs['Roughness'].default_value = P.get('sol_rug', .35)
me = bpy.data.meshes.new('sol'); me.from_pydata([(-6000, -6000, 0), (6000, -6000, 0), (6000, 6000, 0), (-6000, 6000, 0)], [], [(0, 1, 2, 3)]); me.materials.append(ms); sol = bpy.data.objects.new('sol', me); sc.collection.objects.link(sol)
if CARTE:
    t = ms.node_tree; lp = t.nodes.new('ShaderNodeLightPath'); d = t.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.8, .8, .8, 1); x = t.nodes.new('ShaderNodeMixShader'); t.links.new(lp.outputs['Is Camera Ray'], x.inputs[0]); t.links.new(q.outputs[0], x.inputs[1]); t.links.new(d.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], t.nodes['Material Output'].inputs[0])
# lampes : centre, point visé, largeur, hauteur, luminance (même définition dans le shader de la page)
LAMPES = []
for l in P['lampes']:
    A = l['w'] * l['h']; d = bpy.data.lights.new('l', 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = l['w'], l['h']; d.energy = math.pi * A * l['L']; d.color = l.get('c', (1, 1, 1)); o = bpy.data.objects.new('l', d); o.location = l['pos']; o.rotation_euler = (Vector(l['vers']) - Vector(l['pos'])).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); o.visible_camera = False; LAMPES.append((o, d.energy))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; fond = w.node_tree.nodes['Background']; fond.inputs[0].default_value = (1, 1, 1, 1); fond.inputs[1].default_value = P.get('monde', .02)
cam = bpy.data.cameras.new('c'); oc = bpy.data.objects.new('c', cam); sc.collection.objects.link(oc); sc.camera = oc; r = sc.render; cam.clip_end = 20000; cam.clip_start = 5
r.engine = 'CYCLES'; k = sc.cycles; k.device = 'CPU'; k.samples = P.get('n', 32); k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 6; k.use_adaptive_sampling = True; k.adaptive_threshold = .02; r.use_persistent_data = True
r.film_transparent = False; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '16' if CARTE else '8'
if CARTE: sc.view_settings.view_transform = 'Raw'; sc.view_settings.exposure = P.get('expo', 0)
else: sc.view_settings.view_transform = P.get('ton', 'AgX'); sc.view_settings.exposure = P.get('expo', 0); 
if not CARTE and P.get('ton', 'AgX') == 'AgX': sc.view_settings.look = 'AgX - High Contrast'
for v in P['vues']:
    for o in capot.children: o.hide_render = v['capot'] == 'sans'
    capot.matrix_world = Matrix.Translation(M.CH) @ Matrix.Rotation(-math.radians(0 if v['capot'] == 'sans' else v['capot']), 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Z')
    ecran.hide_render = v.get('ecran') is None
    for l_ in list(me_.node_tree.links):
        if l_.to_node == em: me_.node_tree.links.remove(l_)
    if v.get('ecran') == 'image': me_.node_tree.links.new(ti.outputs[0], em.inputs[0]); em.inputs[1].default_value = v.get('force', 1.0)
    elif v.get('ecran'): em.inputs[0].default_value = (*v['ecran'], 1); em.inputs[1].default_value = v.get('force', 1.0)
    for o, e in LAMPES: o.data.energy = e * v.get('studio', 1.0)
    fond.inputs[1].default_value = P.get('monde', .02) * v.get('studio', 1.0)
    if 'ortho' in v:   # appareil orthographique : centre, direction, haut, largeur vue
        cam.type = 'ORTHO'; cam.sensor_fit = 'HORIZONTAL'; cam.ortho_scale = v['ortho']; d = Vector(v['dir']); u = Vector(v['haut']); z = -d.normalized(); x = u.cross(z).normalized(); y = z.cross(x); mt = Matrix((x, y, z)).transposed().to_4x4(); mt.translation = Vector(v['cam'])
        if v.get('repere') == 'capot': mt = capot.matrix_world @ mt
        oc.matrix_world = mt
    else: cam.type = 'PERSP'; cam.sensor_fit = 'HORIZONTAL'; cam.angle = math.radians(v['fov']); oc.location = v['cam']; oc.rotation_euler = (Vector(v['cible']) - Vector(v['cam'])).to_track_quat('-Z', 'Y').to_euler()
    for o in objs + [sol, ecran]: o.visible_camera = True
    if v.get('cacher') == 'capot':
        for o in capot.children: o.visible_camera = False
    if v.get('cacher') == 'socle':
        for o in objs + [sol]:
            if o.parent is None: o.visible_camera = False
    if v.get('cacher') == 'pc':
        for o in objs + [ecran]: o.visible_camera = False
    r.resolution_x, r.resolution_y = v.get('px', P.get('px')); r.filepath = v['sortie']; bpy.ops.render.render(write_still=True); print('VUE', v['sortie'], flush=True)
