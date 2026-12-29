/* Le PC portable, en vraie 3D (WebGL 2, sans bibliothèque). La machine est construite ici, bloc par bloc, à ses vraies cotes en millimètres.
   Lumière : le détail du clavier vient d'une carte calculée d'avance par Blender (pc-lumiere.webp) ; l'ombre du capot, les reflets des quatre
   lampes et la lueur de l'écran sont calculés en direct, à chaque image. pc.js décide de la pose ; ici, on ne fait que la dessiner. */
(function () {
  'use strict';
  var BLANC = 0, NOIR = 1, TOUCHE = 2, CADRE = 3, DALLE = 4, SOMBRE = 5, GOMME = 6, SOL = 7;
  var MODELE = [{"m":5,"g":0,"w":384,"d":252.6,"r":17,"p":[[9.0,1.2],[5.556,1.657],[2.636,2.957],[0.685,4.904],[0.0,7.2],[0.0,14.6],[0.188,15.3],[0.7,15.812],[1.4,16.0]],"x":0,"y":-2,"n":10},{"m":0,"g":0,"w":380.6,"d":249.2,"r":15.6,"p":[[0,15.4],[0.0,16.2],[0.174,16.85],[0.65,17.326],[1.3,17.5]],"x":0,"y":-2,"n":10},{"m":1,"g":0,"w":37,"d":9,"r":3.2,"p":[[0,15],[0.0,18.6],[0.348,19.9],[1.3,20.852],[2.6,21.2]],"x":-131,"y":117.6,"n":4},{"m":1,"g":0,"w":37,"d":9,"r":3.2,"p":[[0,15],[0.0,18.6],[0.348,19.9],[1.3,20.852],[2.6,21.2]],"x":131,"y":117.6,"n":4},{"m":5,"g":0,"w":222,"d":5.5,"r":2.4,"p":[[0,15],[0.0,18.2],[0.295,19.3],[1.1,20.105],[2.2,20.4]],"x":0,"y":121,"n":4},{"m":3,"g":1,"w":381.4,"d":247.4,"r":17.2,"p":[[1.0,0.0],[0.5,0.134],[0.134,0.5],[0.0,1.0],[0,2.4]],"x":0,"y":125.0,"n":10},{"m":0,"g":1,"w":384,"d":250,"r":18.5,"p":[[0.9,1.7],[0.0,2.6],[0.25,3.614],[0.99,4.59],[2.191,5.489],[3.808,6.277],[5.778,6.924],[8.025,7.404],[10.464,7.7],[13.0,7.8]],"x":0,"y":125.0,"n":12},{"m":4,"g":1,"w":344.6,"d":194.4,"r":0.5,"p":[[0,-0.12],[0,0.3]],"x":0,"y":130.8,"n":1},{"m":6,"g":1,"w":13,"d":2.6,"r":1.25,"p":[[0.5,-0.8],[0.146,-0.654],[0.0,-0.3],[0,0.2]],"x":-92,"y":243.8,"n":3},{"m":6,"g":1,"w":13,"d":2.6,"r":1.25,"p":[[0.5,-0.8],[0.146,-0.654],[0.0,-0.3],[0,0.2]],"x":92,"y":243.8,"n":3},{"m":6,"g":1,"w":11,"d":2.6,"r":1.25,"p":[[0.5,-0.8],[0.146,-0.654],[0.0,-0.3],[0,0.2]],"x":-92,"y":9,"n":3},{"m":6,"g":1,"w":11,"d":2.6,"r":1.25,"p":[[0.5,-0.8],[0.146,-0.654],[0.0,-0.3],[0,0.2]],"x":92,"y":9,"n":3},{"m":4,"g":1,"w":5.2,"d":5.2,"r":2.55,"p":[[0.3,-0.2],[0.088,-0.112],[0.0,0.1],[0,0.2]],"x":0,"y":238,"n":5}], TOUCHES = [[-157.04,78.0,16.93,9.0,"esc",1],[-137.11,78.0,16.93,9.0,"f1",1],[-117.18,78.0,16.93,9.0,"f2",1],[-97.25,78.0,16.93,9.0,"f3",1],[-77.32,78.0,16.93,9.0,"f4",1],[-57.39,78.0,16.93,9.0,"f5",1],[-37.46,78.0,16.93,9.0,"f6",1],[-17.54,78.0,16.93,9.0,"f7",1],[2.39,78.0,16.93,9.0,"f8",1],[22.32,78.0,16.93,9.0,"f9",1],[42.25,78.0,16.93,9.0,"f10",1],[62.18,78.0,16.93,9.0,"f11",1],[82.11,78.0,16.93,9.0,"f12",1],[102.04,78.0,16.93,9.0,"suppr",1],[-157.7,62.7,15.6,15.6,"²",0],[-139.1,62.7,15.6,15.6,"1",0],[-120.5,62.7,15.6,15.6,"2",0],[-101.9,62.7,15.6,15.6,"3",0],[-83.3,62.7,15.6,15.6,"4",0],[-64.7,62.7,15.6,15.6,"5",0],[-46.1,62.7,15.6,15.6,"6",0],[-27.5,62.7,15.6,15.6,"7",0],[-8.9,62.7,15.6,15.6,"8",0],[9.7,62.7,15.6,15.6,"9",0],[28.3,62.7,15.6,15.6,"0",0],[46.9,62.7,15.6,15.6,")",0],[65.5,62.7,15.6,15.6,"=",0],[93.4,62.7,34.2,15.6,"←",0],[-153.05,44.1,24.9,15.6,"tab",1],[-129.8,44.1,15.6,15.6,"A",0],[-111.2,44.1,15.6,15.6,"Z",0],[-92.6,44.1,15.6,15.6,"E",0],[-74.0,44.1,15.6,15.6,"R",0],[-55.4,44.1,15.6,15.6,"T",0],[-36.8,44.1,15.6,15.6,"Y",0],[-18.2,44.1,15.6,15.6,"U",0],[0.4,44.1,15.6,15.6,"I",0],[19.0,44.1,15.6,15.6,"O",0],[37.6,44.1,15.6,15.6,"P",0],[56.2,44.1,15.6,15.6,"^",0],[74.8,44.1,15.6,15.6,"$",0],[98.05,44.1,24.9,15.6,"↵",0],[100.38,27.0,20.25,18.6],[-150.72,25.5,29.55,15.6,"maj",1],[-125.15,25.5,15.6,15.6,"Q",0],[-106.55,25.5,15.6,15.6,"S",0],[-87.95,25.5,15.6,15.6,"D",0],[-69.35,25.5,15.6,15.6,"F",0],[-50.75,25.5,15.6,15.6,"G",0],[-32.15,25.5,15.6,15.6,"H",0],[-13.55,25.5,15.6,15.6,"J",0],[5.05,25.5,15.6,15.6,"K",0],[23.65,25.5,15.6,15.6,"L",0],[42.25,25.5,15.6,15.6,"M",0],[60.85,25.5,15.6,15.6,"ù",0],[79.45,25.5,15.6,15.6,"*",0],[-155.38,6.9,20.25,15.6,"↑",0],[-134.45,6.9,15.6,15.6,"<",0],[-115.85,6.9,15.6,15.6,"W",0],[-97.25,6.9,15.6,15.6,"X",0],[-78.65,6.9,15.6,15.6,"C",0],[-60.05,6.9,15.6,15.6,"V",0],[-41.45,6.9,15.6,15.6,"B",0],[-22.85,6.9,15.6,15.6,"N",0],[-4.25,6.9,15.6,15.6,",",0],[14.35,6.9,15.6,15.6,";",0],[32.95,6.9,15.6,15.6,":",0],[51.55,6.9,15.6,15.6,"!",0],[86.43,6.9,48.15,15.6,"↑",0],[-155.38,-11.7,20.25,15.6,"ctrl",1],[-134.45,-11.7,15.6,15.6,"fn",1],[-115.85,-11.7,15.6,15.6],[-94.92,-11.7,20.25,15.6,"alt",1],[-32.15,-11.7,99.3,15.6],[28.3,-11.7,15.6,15.6,"alt gr",1],[46.9,-11.7,15.6,15.6,"ctrl",1],[65.5,-11.7,15.6,15.6,"‹",0],[84.1,-7.05,15.6,6.3],[84.1,-16.35,15.6,6.3],[102.7,-11.7,15.6,15.6,"›",0],[124.12,78.0,9.25,9.0],[136.38,78.0,9.25,9.0],[148.62,78.0,9.25,9.0],[160.88,78.0,9.25,9.0],[124.12,62.7,9.25,15.6],[136.38,62.7,9.25,15.6,"/",0],[148.62,62.7,9.25,15.6,"*",0],[160.88,62.7,9.25,15.6,"-",0],[124.12,44.1,9.25,15.6,"7",0],[136.38,44.1,9.25,15.6,"8",0],[148.62,44.1,9.25,15.6,"9",0],[124.12,25.5,9.25,15.6,"4",0],[136.38,25.5,9.25,15.6,"5",0],[148.62,25.5,9.25,15.6,"6",0],[124.12,6.9,9.25,15.6,"1",0],[136.38,6.9,9.25,15.6,"2",0],[148.62,6.9,9.25,15.6,"3",0],[160.88,34.8,9.25,34.2,"+",0],[160.88,-2.4,9.25,34.2,"↵",0],[130.25,-11.7,21.5,15.6,"0",0],[148.62,-11.7,9.25,15.6,".",0]], PROFIL = [[0.1,17.1],[0,18.5],[0.182,18.988],[0.62,19.17]], TRAITS = [[-52.8,-92.5,53,17.5,3.4,"g"],[0.6,-92.5,53,17.5,3.4,"d"],[-158,98.5,21,6.6,2.0,""]], LAMPES = [{"pos":[-120,450,360],"vers":[0,80,20],"w":1100,"h":200,"L":8.0},{"pos":[-840,-120,320],"vers":[0,0,40],"w":180,"h":800,"L":2.8},{"pos":[820,220,340],"vers":[0,20,40],"w":180,"h":780,"L":4.0},{"pos":[-300,-950,1050],"vers":[0,0,30],"w":900,"h":500,"L":0.55}];
  var LX = 384, LY = 250, CH = [0, 120, 18];

  /* ---------- Un peu d'algèbre : matrices 4 x 4 rangées par colonnes ---------- */
  function fois(a, b) { var r = new Float32Array(16), i, j; for (i = 0; i < 4; i++) for (j = 0; j < 4; j++) r[i * 4 + j] = a[j] * b[i * 4] + a[4 + j] * b[i * 4 + 1] + a[8 + j] * b[i * 4 + 2] + a[12 + j] * b[i * 4 + 3]; return r; }
  function moins(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
  function scal(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  function vect(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
  function unite(a) { var l = Math.hypot(a[0], a[1], a[2]); return [a[0] / l, a[1] / l, a[2] / l]; }
  function appliquer(m, p, w) { return [0, 1, 2].map(function (i) { return m[i] * p[0] + m[4 + i] * p[1] + m[8 + i] * p[2] + m[12 + i] * w; }); }
  /* capot : tourné autour de sa charnière, puis retourné pour que son y monte ; et la transformation inverse */
  function capot(deg) { var a = -deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return new Float32Array([-1, 0, 0, 0, 0, -c, -s, 0, 0, -s, c, 0, CH[0], CH[1], CH[2], 1]); }
  function inverse(m) { var r = new Float32Array(16), i, j, t = [m[12], m[13], m[14]]; for (i = 0; i < 3; i++) { for (j = 0; j < 3; j++) r[i * 4 + j] = m[j * 4 + i]; } for (j = 0; j < 3; j++) r[12 + j] = -(m[j * 4] * t[0] + m[j * 4 + 1] * t[1] + m[j * 4 + 2] * t[2]); r[15] = 1; return r; }

  /* ---------- La forme : un contour à coins ronds, extrudé suivant un profil [(retrait, hauteur), ...].
     forme() rend une fonction : chaque appel ajoute n blocs, et le dernier rend le résultat ---------- */
  function forme() {
    var s = [], f = [];
    function normales(p) {   /* normale (dehors, haut) au début et à la fin de chaque bande, lissée quand l'angle est doux */
      var n = [[0, -1]], r = [], k;
      for (k = 1; k < p.length; k++) { var z = p[k][1] - p[k - 1][1], i = p[k][0] - p[k - 1][0], l = Math.hypot(z, i); n.push([z / l, i / l]); }
      n.push([0, 1]);
      function moy(a, b, bout) { if (a[0] * b[0] + a[1] * b[1] < 0.64) return null; if (bout) return bout; var x = a[0] + b[0], y = a[1] + b[1], l = Math.hypot(x, y); return [x / l, y / l]; }
      for (k = 1; k < n.length - 1; k++) r.push([moy(n[k - 1], n[k], k === 1 && n[0]) || n[k], moy(n[k], n[k + 1], k === n.length - 2 && n[k + 1]) || n[k]]);
      return r;
    }
    function anneau(b, i, nz) {   /* pose un anneau de sommets et rend l'indice du premier */
      var d = s.length / 7, w = b.w / 2 - i, h = b.d / 2 - i, r = Math.max(b.r - i, 0.02), c, k, a;
      for (c = 0; c < 4; c++) for (k = 0; k <= b.n; k++) {
        a = (c + k / b.n) * Math.PI / 2;
        s.push((c === 0 || c === 3 ? w - r : r - w) + r * Math.cos(a) + b.x, (c < 2 ? h - r : r - h) + r * Math.sin(a) + b.y, nz[2], nz[0] * Math.cos(a), nz[0] * Math.sin(a), nz[1], b.m + 8 * b.g);
      }
      return d;
    }
    function bloc(b) {
      var n = 4 * (b.n + 1), p = b.p, nn = normales(p), a, i, j, d, e;
      for (a = 0; a < nn.length; a++) {
        d = anneau(b, p[a][0], [nn[a][0][0], nn[a][0][1], p[a][1]]); e = anneau(b, p[a + 1][0], [nn[a][1][0], nn[a][1][1], p[a + 1][1]]);
        for (i = 0; i < n; i++) { j = (i + 1) % n; f.push(d + i, d + j, e + j, d + i, e + j, e + i); }
      }
      d = anneau(b, p[p.length - 1][0], [0, 1, p[p.length - 1][1]]); for (i = 1; i < n - 1; i++) f.push(d, d + i, d + i + 1);
      if (b.g) { d = anneau(b, p[0][0], [0, -1, p[0][1]]); for (i = 1; i < n - 1; i++) f.push(d, d + i + 1, d + i); }
    }
    var reste = MODELE.concat(TOUCHES.map(function (t) { return { m: TOUCHE, g: 0, w: t[2], d: t[3], r: 1.7, n: 3, x: t[0], y: t[1], p: PROFIL }; }));
    return function (n) {
      while (n-- && reste.length) bloc(reste.shift());
      if (reste.length) return null;
      var sol = f.length, d = s.length / 7;
      [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(function (c) { s.push(c[0] * 7000, c[1] * 7000, 0, 0, 0, 1, SOL); });
      f.push(d, d + 1, d + 2, d, d + 2, d + 3);
      return { s: new Float32Array(s), f: new Uint16Array(f), sol: sol };
    };
  }

  /* ---------- Ce qui est imprimé sur la machine, dessiné à plat avec la police du site : gravures en rouge, traits en vert, touches en
     bleu, et dans une bande de plus, en bas, l'emblème du capot (le « o » de l'accueil et sa goutte) ---------- */
  function imprimer(E, lettre, goutte) {
    var c = document.createElement('canvas'), x = c.getContext('2d'); c.width = 400 * E; c.height = 320 * E;
    x.fillStyle = '#000'; x.fillRect(0, 0, c.width, c.height); x.globalCompositeOperation = 'lighter'; x.setTransform(E, 0, 0, E, 200 * E, 135 * E);
    function cadre(a, b, l, h, r) { x.beginPath(); x.moveTo(a + r[0], b); x.arcTo(a + l, b, a + l, b + h, r[1]); x.arcTo(a + l, b + h, a, b + h, r[2]); x.arcTo(a, b + h, a, b, r[3]); x.arcTo(a, b, a + l, b, r[0]); x.closePath(); }
    TOUCHES.forEach(function (t) {
      var a = t[0] - t[2] / 2, b = -t[1] - t[3] / 2; x.fillStyle = '#00F'; cadre(a, b, t[2], t[3], [1.7, 1.7, 1.7, 1.7]); x.fill();
      if (t[4]) { x.fillStyle = '#F00'; x.font = '500 ' + (t[5] ? 3.1 : 5.6) + 'px Inter, sans-serif'; x.fillText(t[4], a + 2.2, b + (t[5] ? 3.8 : 6.0)); }
    });
    x.strokeStyle = '#0F0'; x.lineWidth = 0.36;
    TRAITS.forEach(function (t) { var r = t[4]; cadre(t[0] - t[2] / 2, -t[1] - t[3] / 2, t[2], t[3], t[5] === 'g' ? [0.1, 0.1, 0.1, r] : t[5] === 'd' ? [0.1, 0.1, r, 0.1] : [r, r, r, r]); x.stroke(); });
    if (lettre) { x.setTransform(E, 0, 0, E, 200 * E, 295 * E); x.scale(0.07, 0.07); x.translate(-lettre.x, -lettre.y); x.fillStyle = '#F00'; x.fill(new Path2D(lettre.d)); x.fillStyle = x.strokeStyle = '#0F0'; x.lineWidth = 14; x.fill(new Path2D(goutte)); x.stroke(new Path2D(goutte)); }
    return c;
  }

  /* ---------- Les programmes de la carte graphique ---------- */
  var SOMMET = `#version 300 es
  layout(location = 0) in vec3 aP; layout(location = 1) in vec3 aN; layout(location = 2) in float aM;
  uniform mat4 uVue, uCapot; centroid out vec3 vP, vN, vL; flat out int vM, vG;
  void main() {
    float g = step(7.5, aM); vec4 p = vec4(aP, 1.0); vN = aN; vL = aP; vG = int(g); vM = int(aM - 8.0 * g + 0.5);
    if (g > 0.5) { p = uCapot * p; vN = mat3(uCapot) * aN; }
    vP = p.xyz; gl_Position = uVue * p;
  }`;
  var POINT = `#version 300 es
  precision highp float; precision highp int;
  centroid in vec3 vP, vN, vL; flat in int vM, vG; out vec4 sortie;
  uniform mat4 uCapot, uInv; uniform vec3 uOeil, uEcran; uniform float uStudio, uGain, uImage, uPage, uOuvert;
  uniform vec3 uLc[4], uLu[4], uLv[4], uLn[4], uKc[4], uKu[4]; uniform vec3 uLt[4];   /* lampes : centre, demi-axes unitaires, normale ; centre et grand axe vus du capot ; demi-largeur, demi-hauteur, luminance */
  uniform sampler2D tCarte, tDessus, tDemarrage;
  const float PI = 3.14159265;
  const vec2 LID = vec2(192.0, 125.0), DAL = vec2(172.3, 97.2); const float DALY = 130.8, PLAT = 17.5;

  float bord(float x) { return smoothstep(-1.55, 1.55, x); }
  float dans(float x, float h, float s) { return bord((h - x) / s) * bord((h + x) / s); }        /* part d'une bande de demi-largeur h, vue avec un flou s */
  float carte(vec2 p, int n) { vec2 u = vec2((p.x + 200.0) / 400.0, (135.0 - p.y) / 270.0); u = clamp(u, 0.004, 0.996); float v = textureLod(tCarte, vec2((u.x + float(n % 3)) / 3.0, (u.y + float(n / 3)) / 2.0), 0.0).r; return v * v; }

  /* lumière reçue d'une lampe : quatre points le long de son grand axe, le capot peut en cacher une partie */
  float recu(int i, vec3 p, vec3 n, vec3 pc, bool ombre, out float libre) {
    float hu = uLt[i].x, hv = uLt[i].y, tot = 0.0, vu = 0.0; bool large = hu > hv; vec3 axe = large ? uLu[i] * hu : uLv[i] * hv;
    float pas = (large ? hu : hv) * 0.25, trav = large ? hv : hu;
    for (int k = 0; k < 4; k++) {
      float q = -0.75 + 0.5 * float(k); vec3 l = uLc[i] + axe * q - p; float d2 = dot(l, l), d = sqrt(d2); l /= d;
      float w = max(dot(n, l), 0.0) * max(-dot(uLn[i], l), 0.0) / d2, v = 1.0;
      if (ombre) {
        vec3 b = uKc[i] + uKu[i] * q; float t = pc.z / (pc.z - b.z);
        if (pc.z < 0.0 && b.z > 0.0) { vec2 h = mix(pc.xy, b.xy, t) - vec2(0.0, LID.y); float s = max(pas, trav * 0.6) * t + 2.0; v = 1.0 - dans(h.x, LID.x, s) * dans(h.y, LID.y, s); }
      }
      tot += w; vu += w * v;
    }
    libre = tot > 0.0 ? vu / tot : 0.0;
    return vu * hu * hv;                                                                          /* aire / 4 échantillons = hu hv */
  }

  vec3 plateau(vec2 q, vec3 pc) {   /* éclairement du dessus du socle : carte calculée d'avance, ombre du capot en direct, lueur de l'écran */
    float e = 0.0, l; vec3 p = vec3(q, PLAT);
    for (int i = 0; i < 4; i++) { recu(i, p, vec3(0.0, 0.0, 1.0), pc, true, l); e += carte(q, i) * l * uLt[i].z; }
    return vec3(e * uStudio + 0.012 * uStudio * uOuvert) + uEcran * carte(q, 4);
  }

  /* ce que voit un rayon réfléchi : les lampes, le capot qui les cache, l'écran allumé. al : ouverture du flou */
  vec3 miroir(vec3 p, vec3 r, float al, float cosv, int g) {   /* g : 0 socle, 1 capot (il ne se cache pas lui-même), 2 sol (il s'éteint au pied des lampes) */
    vec3 c = vec3(0.0); float cache = 0.0, bas = r.z < 0.0 ? p.z / -r.z : 1e6;
    for (int i = 0; i < 4; i++) {
      float den = dot(r, uLn[i]); if (den > -0.03) continue;
      float t = dot(uLc[i] - p, uLn[i]) / den; if (t <= 0.0) continue;
      vec3 h = p + r * t - uLc[i]; float s = t * al;
      c += uLt[i].z * dans(dot(h, uLu[i]), uLt[i].x, s) * dans(dot(h, uLv[i]), uLt[i].y, s * 1.15 / max(-den, 0.25)) * smoothstep(-0.03, -0.12, den) * smoothstep(0.5 * t, 1.1 * t, bas) * (g == 2 ? smoothstep(120.0, 1000.0, t) : 1.0);
    }
    c *= uStudio;
    if (g != 1) {
      vec3 q = (uInv * vec4(p, 1.0)).xyz, d = mat3(uInv) * r;
      if (abs(d.z) > 1e-4) {
        float t = -q.z / d.z;
        if (t > 0.0) {
          vec2 h = q.xy + d.xy * t; float s = max(t * al, 0.6);
          cache = dans(h.x, LID.x, s) * dans(h.y - LID.y, LID.y, s); c *= 1.0 - cache;
          if (q.z < 0.0) c += uEcran * dans(h.x, DAL.x, s) * dans(h.y - DALY, DAL.y, s);
        }
      }
    }
    return c + 0.012 * uStudio * (1.0 - cache);
  }
  float fresnel(float c, float rug) { float f = 1.0 - c, f2 = f * f; return 0.04 + (max(1.0 - rug, 0.04) - 0.04) * f2 * f2 * f; }
  vec3 rendu(vec3 x) { vec3 g = pow(max(x * uGain - 0.0011, 0.0), vec3(1.143)); return g / (g * 0.99 + 0.169); }   /* courbe de pellicule, relevée sur les rendus de Blender */

  vec2 dessus(vec2 p) { return vec2((p.x + 200.0) / 400.0, (135.0 - p.y) / 320.0); }

  void main() {
    vec3 n = normalize(vN), v = uOeil - vP; float dist = length(v); v /= dist; bool verre = vM == ${DALLE}; if (verre) n = -uCapot[2].xyz; float nv = dot(n, v); if (nv < 0.0) { n = normalize(n - v * nv * 1.02); nv = 0.0; } float cv = max(nv, verre ? 0.02 : 0.2);
    vec3 r = reflect(-v, n), pc = (uInv * vec4(vP, 1.0)).xyz, e = vec3(0.0), col; float rug = 0.42, l;
    vec3 dx = dFdx(n), dy = dFdy(n); float var = min(0.5 * (dot(dx, dx) + dot(dy, dy)), 0.12);     /* arêtes très fines : le reflet s'élargit au lieu de scintiller */
    float gris = 0.02; vec4 des = vec4(0.0);
    vec2 q0 = dessus(vP.xy), gx = dFdx(q0), gy = dFdy(q0), q = vP.xy + r.xy * (PLAT - vP.z) / min(r.z, -0.002), q1 = dessus(q), hx = dFdx(q1), hy = dFdy(q1);
    vec4 marque = texture(tDessus, dessus(vec2(vL.x, vL.y - 285.0)));
    vec2 ecran = vec2(0.5 - vL.x / (2.0 * DAL.x), 0.5 - (vL.y - DALY) / (2.0 * DAL.y)); vec3 allume = texture(tDemarrage, ecran).rgb;

    if (vM == ${SOL}) {
      /* sol noir satiné : reflets des lampes, cachés par la machine, et ombre de contact */
      vec2 b0 = vP.xy + vec2(0.0, 2.0), k = abs(b0) - vec2(192.0, 126.3) + 17.0; float bordure = length(max(k, 0.0)) + min(max(k.x, k.y), 0.0) - 17.0;
      /* le socle, vu par le rayon réfléchi : on suit le rayon, et on garde l'endroit où il passe le plus près, compté en largeur de flou */
      float libre = 1.0, t = 3.0;
      for (int k = 0; k < 9; k++) {
        vec3 s = vec3(b0, -20.0) + r * t; vec2 w = abs(s.xy) - vec2(192.0, 126.3) + 17.0; float d = length(max(w, 0.0)) + min(max(w.x, w.y), 0.0) - 17.0;
        float h = length(max(vec2(d, s.z), 0.0)) + min(max(d, s.z), 0.0); libre = min(libre, bord(h / (t * 0.3 + 3.0))); t += max(abs(h), 9.0) * 0.8;
      }
      vec3 m = miroir(vP, r, 0.46, cv, 2) * fresnel(cv, 0.35) * libre * 0.85;
      col = rendu(m * smoothstep(-3.0, 10.0, bordure)); col *= smoothstep(1900.0, 700.0, length(vP.xy));
      float bruit = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5; col = max(col + bruit / 255.0, 0.0);
      sortie = vec4(col, max(col.r, max(col.g, col.b))); return;
    }

    if (vG == 0) {
      des = textureGrad(tDessus, q0, gx, gy);
      gris = vM == ${BLANC} ? mix(0.80, 0.20, des.g * step(17.2, vP.z)) : vM == ${TOUCHE} ? mix(0.018, 0.62, des.r * step(18.5, vP.z)) : vM == ${SOMBRE} ? 0.036 : 0.022;
      if (n.z > 0.35) e = plateau(vP.xy, pc);
      else { for (int i = 0; i < 4; i++) e += recu(i, vP, n, pc, true, l) * uLt[i].z * uStudio; e += 0.03 * uStudio; if (vM == ${TOUCHE} || vP.z > 17.6) e = mix(e, plateau(vP.xy, pc), 0.6); }
    } else {
      gris = vM == ${BLANC} ? 0.80 : vM == ${CADRE} ? 0.016 : vM == ${DALLE} ? 0.003 : 0.012;
      if (vM != ${DALLE}) { for (int i = 0; i < 4; i++) e += recu(i, vP, n, pc, false, l) * uLt[i].z * uStudio; e += 0.03 * uStudio; }
    }
    rug = vM == ${BLANC} ? 0.36 : vM == ${DALLE} ? 0.05 : vM == ${GOMME} ? 0.8 : 0.43;
    float al = sqrt(pow(2.0 * rug * rug, 2.0) + var); vec3 spec = miroir(vP, r, al, cv, vG) * fresnel(cv, rug);
    if (vM == ${BLANC}) spec += 0.35 * miroir(vP, r, sqrt(0.0026 + var), cv, vG) * fresnel(cv, 0.16);
    if (vG == 1 && vL.z > 7.7 && abs(vL.x) < 24.0 && abs(vL.y - 125.0) < 24.0) {   /* l'emblème du capot : un anneau de métal poli, une goutte plus claire */
      float m = max(marque.r, marque.g), clair = marque.g * (0.10 + 0.55 * smoothstep(-9.0, 9.0, vL.y - 125.0)); gris = mix(gris, 0.02 + clair, m); spec = mix(spec, miroir(vP, r, 0.1, cv, 1) * mix(0.08, 0.2, marque.g) + 0.004, m);
    }
    if (vG == 1 && vL.z < 1.0 && r.z < -0.001) {   /* face intérieure du capot : le clavier se reflète dans la dalle, comme sur la vraie machine */
      float ici = dans(q.x, 190.0, 3.0) * dans(q.y, 126.0, 3.0);
      if (ici > 0.0) {
        vec4 t = textureGrad(tDessus, q1, hx, hy); vec3 qc = (uInv * vec4(q, PLAT, 1.0)).xyz;
        float noir = smoothstep(0.35, 0.65, t.b); vec3 vu = plateau(q, qc) / PI * mix(mix(0.80, 0.20, t.g), mix(0.018, 0.62, t.r), noir);
        if (vM == ${DALLE}) spec += vu * ici * fresnel(cv, 0.05); else spec += vu * ici * fresnel(cv, rug) * 0.6;
      }
    }
    if (vG == 1) { float creux = mix(1.0, smoothstep(0.0, 5.0, vL.y), smoothstep(5.0, 3.0, vL.z)); e *= creux; spec *= creux; }   /* au ras de la charnière, plus de lumière */
    if (vG == 0 && vP.y > 112.0 && vP.z > 17.6) { float abri = smoothstep(21.0, 17.6, vP.z); e *= abri; spec *= abri * abri; }   /* le haut des charnières se glisse sous le capot */
    col = rendu(e * gris / PI + spec);
    if (vM == ${DALLE} && vL.y > 30.0 && vL.y < 232.0 && uImage > 0.0) {   /* écran allumé */
      col = mix(col, mix(allume, vec3(1.0), uPage) + col * 0.35, uImage);   /* sous la page affichée, du blanc : aucun liseré bleu à ses bords */
    }
    float bruit = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5;
    sortie = vec4(max(col + bruit / 255.0, 0.0), 1.0);
  }`;

  /* pret(moteur) est appelé quand tout est compilé, ou pret(null) si la carte graphique ne suit pas : pc.js garde alors la version sans 3D */
  window.PC3D = function (toile, carte, demarrage, lettre, goutte, pret) {
    var gl = toile.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: true, failIfMajorPerformanceCaveat: true, powerPreference: 'high-performance' });
    if (!gl || gl.getParameter(gl.MAX_TEXTURE_SIZE) < 4096) { pret(null); return; }
    function compiler(type, code) { var s = gl.createShader(type); gl.shaderSource(s, code); gl.compileShader(s); return s; }
    var pr = gl.createProgram(), sommet = compiler(gl.VERTEX_SHADER, SOMMET), point = compiler(gl.FRAGMENT_SHADER, POINT), arriere = gl.getExtension('KHR_parallel_shader_compile');
    gl.attachShader(pr, sommet); gl.attachShader(pr, point); gl.linkProgram(pr);
    var faire = forme(), g, dessin, moteur, aniso = gl.getExtension('EXT_texture_filter_anisotropic');
    function texture(im, i) {
      gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      if (i) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, im);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      if (i === 0) gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);   /* tuiles : pas de versions réduites, elles déborderaient l'une sur l'autre */
      else { gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 8); }
    }
    /* petites étapes, une par moment libre : la page reste fluide pendant ce temps. true : à refaire, pas encore fini ; false : abandon */
    var etapes = [
      function () { g = faire(24); return g ? undefined : true; },
      function () { dessin = imprimer(window.devicePixelRatio * window.innerWidth > 1300 ? 6 : 4, lettre, goutte); },
      function () { texture(carte, 0); }, function () { texture(dessin, 1); dessin = null; }, function () { texture(demarrage, 2); },
      function () { if (arriere && !gl.getProgramParameter(pr, arriere.COMPLETION_STATUS_KHR)) return true; if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return false; },
      function () { moteur = monter(gl, pr, toile, g); }
    ], repos = window.requestIdleCallback ? function (f) { window.requestIdleCallback(f, { timeout: 400 }); } : function (f) { window.setTimeout(f, 24); };
    (function avancer() {
      var r = gl.isContextLost() ? false : etapes[0]();
      if (r === false) { pret(null); return; }
      if (r !== true) etapes.shift();
      if (etapes.length) repos(avancer); else pret(moteur);
    }());
  };

  function monter(gl, pr, toile, g) {
    gl.useProgram(pr);
    var lieux = {}; function u(nom) { if (!(nom in lieux)) lieux[nom] = gl.getUniformLocation(pr, nom); return lieux[nom]; }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, g.s, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.f, gl.STATIC_DRAW);
    [[0, 3, 0], [1, 3, 12], [2, 1, 24]].forEach(function (a) { gl.enableVertexAttribArray(a[0]); gl.vertexAttribPointer(a[0], a[1], gl.FLOAT, false, 28, a[2]); });
    gl.uniform1i(u('tCarte'), 0); gl.uniform1i(u('tDessus'), 1); gl.uniform1i(u('tDemarrage'), 2);
    var lampes = LAMPES.map(function (l) {
      var n = unite(moins(l.vers, l.pos)), z = [-n[0], -n[1], -n[2]], haut = Math.abs(z[2]) > 0.999 ? [0, 1, 0] : [0, 0, 1], x = unite(vect(haut, z));
      return { c: l.pos, u: x, v: vect(z, x), n: n, t: [l.w / 2, l.h / 2, l.L] };
    });
    function plat(k) { return new Float32Array([].concat.apply([], lampes.map(function (l) { return l[k]; }))); }
    gl.uniform3fv(u('uLc'), plat('c')); gl.uniform3fv(u('uLu'), plat('u')); gl.uniform3fv(u('uLv'), plat('v')); gl.uniform3fv(u('uLn'), plat('n')); gl.uniform3fv(u('uLt'), plat('t'));
    gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); gl.clearColor(0, 0, 0, 0);

    return {
      /* e : { cam, cible : en mm ; F : focale en px ; cx, cy : où tombe la cible, en px ; L, H : taille de la vue en px ; angle : capot ; studio, gain ; ecran : lumière émise ; image : 0 éteint, 1 allumé ; page : 0 démarrage, 1 page blanche } */
      dessiner: function (e) {
        var z = unite(moins(e.cam, e.cible)), x = unite(vect([0, 0, 1], z)), y = vect(z, x), pres = 8, loin = 9000;
        var vue = new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -scal(x, e.cam), -scal(y, e.cam), -scal(z, e.cam), 1]);
        var P = new Float32Array([2 * e.F / e.L, 0, 0, 0, 0, 2 * e.F / e.H, 0, 0, 1 - 2 * e.cx / e.L, 2 * e.cy / e.H - 1, -(loin + pres) / (loin - pres), -1, 0, 0, -2 * loin * pres / (loin - pres), 0]);
        var C = capot(e.angle), I = inverse(C);
        gl.viewport(0, 0, toile.width, toile.height); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        gl.uniformMatrix4fv(u('uVue'), false, fois(P, vue)); gl.uniformMatrix4fv(u('uCapot'), false, C); gl.uniformMatrix4fv(u('uInv'), false, I);
        gl.uniform3fv(u('uOeil'), e.cam); gl.uniform3fv(u('uEcran'), e.ecran); gl.uniform1f(u('uStudio'), e.studio); gl.uniform1f(u('uGain'), e.gain); gl.uniform1f(u('uImage'), e.image); gl.uniform1f(u('uPage'), e.page || 0); gl.uniform1f(u('uOuvert'), Math.min(1, e.angle / 45));
        gl.uniform3fv(u('uKc'), new Float32Array([].concat.apply([], lampes.map(function (l) { return appliquer(I, l.c, 1); }))));
        gl.uniform3fv(u('uKu'), new Float32Array([].concat.apply([], lampes.map(function (l) { var g = l.t[0] > l.t[1], a = g ? l.u : l.v, k = g ? l.t[0] : l.t[1]; return appliquer(I, [a[0] * k, a[1] * k, a[2] * k], 0); }))));
        gl.depthMask(false); gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_SHORT, g.sol * 2); gl.depthMask(true);
        gl.drawElements(gl.TRIANGLES, g.sol, gl.UNSIGNED_SHORT, 0);
      }
    };
  }
}());
