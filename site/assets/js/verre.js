/* Le verre vivant. Trois effets, sans bibliothèque, qui ne bougent que si on les sollicite (souris, doigt, défilement) : au repos, rien ne se calcule.
   1. La goutte quitte sa lettre, glisse sur le nom et le déforme comme une vraie loupe, puis rentre chez elle.
   2. La lumière prise dans le verre fumé suit la lecture (phrase de présentation) et la souris (fin de page).
   3. Le bord des pièces de verre (barre, réglette) s'éclaire du côté de la souris.
   Sans WebGL 2, en mouvement réduit ou avec SITE['effets'] vide, la page garde ses images fixes : rien ne manque. */
(function () {
  'use strict';
  var S = window.SITE, $ = S.$, borne = S.borne, lisse = S.lisse, voulus = (S.racine.dataset.effets || '').split(' ');
  if (S.calme) return;
  function veut(e) { return voulus.indexOf(e) >= 0; }

  /* ---------- Outil : une toile WebGL 2 qui couvre un élément, avec un seul programme ---------- */
  var SOMMETS = '#version 300 es\nvoid main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);gl_Position=vec4(p,0.,1.);}';
  function toile(hote, avant, fragments) {
    var c = S.el('canvas', 'toile'), g, p, u = {}, o;
    c.setAttribute('aria-hidden', 'true');
    g = c.getContext('webgl2', { alpha: true, antialias: false, premultipliedAlpha: true, failIfMajorPerformanceCaveat: true, powerPreference: 'low-power' });
    if (!g) return null;
    function monter() {
      p = g.createProgram(); u = {};
      [[g.VERTEX_SHADER, SOMMETS], [g.FRAGMENT_SHADER, fragments]].forEach(function (x) { var s = g.createShader(x[0]); g.shaderSource(s, x[1]); g.compileShader(s); g.attachShader(p, s); });
      g.linkProgram(p);
      return g.getProgramParameter(p, g.LINK_STATUS);
    }
    if (!monter()) return null;
    hote.insertBefore(c, avant || null);
    o = {
      g: g, c: c, L: 0, H: 0, d: 1, perdue: false, refaite: null,
      tailler: function (max) {
        o.L = c.clientWidth; o.H = c.clientHeight; o.d = Math.min(window.devicePixelRatio || 1, max);
        var l = Math.round(o.L * o.d), h = Math.round(o.H * o.d);
        if (c.width !== l || c.height !== h) { c.width = l; c.height = h; }
        g.viewport(0, 0, l, h);
      },
      lieu: function (n) { if (!(n in u)) u[n] = g.getUniformLocation(p, n); return u[n]; },
      utiliser: function () { g.useProgram(p); },
      vider: function () { g.disable(g.SCISSOR_TEST); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); }
    };
    /* le système peut reprendre la carte graphique à tout moment : la page revient alors à ses images fixes, puis la toile se refait */
    c.addEventListener('webglcontextlost', function (e) { e.preventDefault(); o.perdue = true; if (o.partie) o.partie(); });
    c.addEventListener('webglcontextrestored', function () { if (monter()) { o.perdue = false; if (o.refaite) o.refaite(); } });
    return o;
  }

  /* ---------- 1. La goutte ---------- */
  var GOUTTE = '#version 300 es\nprecision highp float;' +
    'uniform sampler2D uNom;uniform vec2 uTaille;uniform float uD;uniform vec3 uG[3];uniform vec2 uElan;uniform float uSortie;out vec4 sortie;' +
    /* union douce : deux gouttes proches se rejoignent par un col, qui casse quand elles s'éloignent */
    'float unir(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}' +
    'float forme(vec2 p){vec2 d=p-uG[0].xy;float s=length(uElan);if(s>.001){vec2 e=uElan/s;d=vec2(dot(d,e)/(1.+s),dot(d,vec2(-e.y,e.x))*(1.+s*.6));}' +
    'float f=length(d)-uG[0].z;for(int i=1;i<3;i++)if(uG[i].z>.5)f=unir(f,length(p-uG[i].xy)-uG[i].z,uG[0].z*.5);return f;}' +
    'vec4 lire(vec2 p){return texture(uNom,p/uTaille);}' +
    'void main(){vec2 p=vec2(gl_FragCoord.x,uTaille.y*uD-gl_FragCoord.y)/uD;float R=max(uG[0].z,1.),d=forme(p);' +
    'float o=.2*(1.-smoothstep(-R*.45,R*.5,forme(p-vec2(R*.1,R*.24))));vec4 dessous=vec4(0.,0.,0.,o);' +
    'float dedans=1.-smoothstep(-.8/uD,.8/uD,d);if(dedans<=0.){sortie=dessous*uSortie;return;}' +
    'vec2 g=vec2(forme(p+vec2(.75,0.))-forme(p-vec2(.75,0.)),forme(p+vec2(0.,.75))-forme(p-vec2(0.,.75)));g/=max(length(g),1e-4);' +
    'float t=clamp(-d/R,0.,1.),b=1.-t;vec3 n=normalize(vec3(g*b,sqrt(max(1.-b*b,0.))+.04));' +
    /* grossit au milieu, plie fort au bord, et sépare un peu les couleurs là où le verre est le plus courbe */
    'vec2 v=g*R*(.62*pow(b,5.)-.215*(1.-t));float k=.1*b*b*b;' +
    'vec4 A=lire(p+v*(1.-k)),B=lire(p+v),C=lire(p+v*(1.+k));vec3 c=vec3(mix(1.,A.r,A.a),mix(1.,B.g,B.a),mix(1.,C.b,C.a));' +
    'c*=1.-.36*pow(b,5.);' +
    'float e1=pow(max(dot(reflect(normalize(vec3(.5,.7,-.55)),n),vec3(0.,0.,1.)),0.),55.),e2=pow(max(dot(reflect(-normalize(vec3(.62,.52,.58)),n),vec3(0.,0.,1.)),0.),200.);' +
    'float feu=pow(max(dot(g,normalize(vec2(.55,.75))),0.),3.)*smoothstep(.02,.09,t)*(1.-smoothstep(.09,.5,t));' +
    'c+=e1*.9+e2*.55+feu*.5;vec3 r=reflect(vec3(0.,0.,-1.),n);' +
    'c+=.1*smoothstep(.12,.3,-r.x)*(1.-smoothstep(.62,.8,-r.x))*smoothstep(.18,.34,-r.y)*(1.-smoothstep(.7,.86,-r.y));' +
    'c=mix(c,vec3(.05,.06,.08),(1.-smoothstep(0.,1.6,abs(d+.8)))*.22);' +
    'sortie=(vec4(clamp(c,0.,1.),1.)*dedans+dessous*(1.-dedans))*uSortie;}';
  function goutte() {
    var scene = $('#scene'), hote = $('.scene-nom'), o = toile(hote, null, GOUTTE);
    if (!o) return;
    var g = o.g, image = document.createElement('canvas'), texture, nom, prise, boite, nid, R, haut = true, endormir = 0, visite = [], dehors = false;
    o.c.classList.add('toile-goutte');
    /* une image du nom, faite avec les mêmes tracés que la page : c'est ce que le verre regarde */
    function peindreNom() {
      nom = S.$$('.nom').filter(function (n) { return n.getClientRects().length; })[0]; prise = $('.goutte', nom);
      S.$$('.goutte').forEach(function (x) { x.style.opacity = ''; });
      o.tailler(2);
      var h = hote.getBoundingClientRect(), avant = nom.style.transform; nom.style.transform = '';
      var r = nom.getBoundingClientRect(), vb = nom.viewBox.baseVal, u = r.width / vb.width, x = image.getContext('2d'), f = u * o.d;
      nom.style.transform = avant;
      image.width = o.c.width; image.height = o.c.height;
      var ox = (r.left - h.left) * o.d, oy = (r.top - h.top) * o.d;
      x.fillStyle = getComputedStyle(nom).fill;
      S.$$('.lettre', nom).forEach(function (l) {
        var m = /translate\(([-\d.]+) ([-\d.]+)\)/.exec(l.getAttribute('transform')) || [0, 0, 0];
        x.setTransform(f, 0, 0, f, ox + (+m[1] - vb.x) * f, oy + (+m[2] - vb.y) * f);
        x.fill(new Path2D($(l.getAttribute('href')).getAttribute('d')));
      });
      boite = { x: r.left - h.left, y: r.top - h.top, l: r.width, h: r.height };
      nid = [boite.x + nom.dataset.cx * u, boite.y + nom.dataset.cy * u, Math.min(nom.dataset.rx, nom.dataset.ry) * u];
      R = borne(nid[2] * 2.7, 40, Math.min(o.L * 0.17, 190));
      if (texture) g.deleteTexture(texture);
      texture = g.createTexture(); g.bindTexture(g.TEXTURE_2D, texture);
      g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, image);
      [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]].forEach(function (q) { g.texParameteri(g.TEXTURE_2D, q[0], q[1]); });
    }
    function rendre(x, v) {
      if (o.perdue) return;
      var s = borne(x[2], 0, 1), vit = Math.hypot(v[0], v[1]), e = Math.min(vit / 3200, 0.3), rayon = nid[2] + (R - nid[2]) * s;
      prise.style.opacity = s > 0.004 ? 1 - lisse(0.02, 0.3, s) : '';
      o.vider();
      if (s < 0.004) return;
      /* la goutte, ce qui reste dans la lettre (elle s'en détache par un col), et une petite qui la suit */
      var reste = nid[2] * (1 - lisse(0.25, 0.95, s)), suit = R * 0.2 * lisse(0.6, 1, s);
      var gouttes = [x[0], x[1], rayon, nid[0], nid[1], reste, x[3], x[4], suit], x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, i;
      for (i = 0; i < 9; i += 3) { var q = gouttes[i + 2] < 0.5 ? 0 : gouttes[i + 2] * (1.1 + e) + rayon * 0.8; if (q) { x0 = Math.min(x0, gouttes[i] - q); x1 = Math.max(x1, gouttes[i] + q); y0 = Math.min(y0, gouttes[i + 1] - q); y1 = Math.max(y1, gouttes[i + 1] + q); } }
      g.enable(g.SCISSOR_TEST);   /* on ne calcule que le rectangle autour des gouttes */
      g.scissor(Math.floor(x0 * o.d), Math.floor((o.H - y1) * o.d), Math.ceil((x1 - x0) * o.d), Math.ceil((y1 - y0) * o.d));
      o.utiliser(); g.bindTexture(g.TEXTURE_2D, texture);
      g.uniform2f(o.lieu('uTaille'), o.L, o.H); g.uniform1f(o.lieu('uD'), o.d); g.uniform3fv(o.lieu('uG'), gouttes);
      g.uniform2f(o.lieu('uElan'), vit ? v[0] / vit * e : 0, vit ? v[1] / vit * e : 0); g.uniform1f(o.lieu('uSortie'), lisse(0, 0.16, s));
      g.drawArrays(g.TRIANGLES, 0, 3);
    }
    peindreNom();
    var RAIDEURS = [62, 62, 40, 26, 26], ressort = S.ressort([nid[0], nid[1], 0, nid[0], nid[1]], 62, 12.5, rendre, 0.004);
    function aller(px, py) {
      dehors = true;
      var x = borne(px, Math.max(boite.x, R * 1.02), Math.min(boite.x + boite.l, o.L - R * 1.02)), y = borne(py, boite.y + R * 0.25, Math.max(boite.y + R * 0.25, boite.y + boite.h - R * 0.8));   /* jamais sur la ligne du métier */
      ressort.vers([x, y, 1, x - R * 0.5, y + R * 1.02], { raideurs: RAIDEURS });
    }
    function rentrer() { window.clearTimeout(endormir); if (!dehors) return; dehors = false; ressort.vers([nid[0], nid[1], 0, nid[0], nid[1]], { raideurs: [80, 80, 46, 90, 90] }); }
    function fin() { visite.forEach(window.clearTimeout); visite = []; }
    function suivre(e) {
      if (!haut) return;
      var h = hote.getBoundingClientRect(), px = e.clientX - h.left, py = e.clientY - h.top, m = R * 0.9;
      if (px < boite.x - m || px > boite.x + boite.l + m || py < boite.y - m || py > boite.y + boite.h + m * 0.5) { if (dehors && !visite.length && e.pointerType === 'mouse') { window.clearTimeout(endormir); endormir = window.setTimeout(rentrer, 500); } return; }
      fin(); aller(px, py); window.clearTimeout(endormir); endormir = window.setTimeout(rentrer, e.pointerType === 'mouse' ? 4200 : 2200);
    }
    scene.addEventListener('pointermove', suivre, { passive: true }); scene.addEventListener('pointerdown', suivre, { passive: true });
    scene.addEventListener('pointerleave', function (e) { if (!visite.length && e.pointerType === 'mouse') rentrer(); });   /* un doigt qui se lève n'est pas un départ */
    /* au défilement, elle rentre : c'est par elle qu'on entre dans la page */
    S.auDefilement(function (y) { haut = y < 12; if (!haut) { fin(); if (dehors) { dehors = false; ressort.vers([nid[0], nid[1], 0, nid[0], nid[1]], { direct: y > o.H * 0.045, raideurs: [170, 170, 170, 170, 170] }); } } });
    function refaire() { fin(); ressort.arreter(); peindreNom(); dehors = false; ressort.vers([nid[0], nid[1], 0, nid[0], nid[1]], { direct: true }); }
    var attente = 0, large = window.innerWidth;
    window.addEventListener('resize', function () { if (window.innerWidth === large && Math.abs(o.c.clientHeight - o.H) < 120) return; large = window.innerWidth; window.clearTimeout(attente); attente = window.setTimeout(refaire, 160); }, { passive: true });
    o.partie = function () { ressort.arreter(); prise.style.opacity = ''; dehors = false; }; o.refaite = refaire;
    /* une seule présentation, au chargement, de moins de cinq secondes : elle montre que le verre se prend en main */
    if (haut && document.visibilityState === 'visible') [[1500, 0.2, 0.46], [2500, 0.84, 0.5], [3500, 0.6, 0.4]].forEach(function (q, i) { visite.push(window.setTimeout(function () { if (haut) aller(boite.x + boite.l * q[1], boite.y + boite.h * q[2]); if (i === 2) { visite = []; endormir = window.setTimeout(rentrer, 500); } }, q[0])); });
  }

  /* ---------- 2. La lumière dans le verre fumé ---------- */
  var LUMIERE = '#version 300 es\nprecision highp float;uniform vec2 uTaille;uniform vec2 uL;uniform float uP,uMax;uniform vec3 uA,uB;out vec4 sortie;' +
    'float h(vec2 p){p=fract(p*vec2(.1031,.103));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);}' +
    'float b(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}' +
    'float f(vec2 p){return b(p)*.6+b(p*2.03+7.1)*.28+b(p*4.1+3.7)*.12;}' +
    /* la lumière prise dans un verre épais : de grands plis soyeux, un bord net d'un côté, un dégradé de l'autre */
    'float plis(vec2 p,float s){vec2 q=p+.85*vec2(f(p*.55+s*.35),f(p*.55+vec2(5.2,1.3)-s*.35));float w=q.x*.8+q.y*1.25+.5*f(q*.8+s*.2),x=fract(w*1.15);' +
    'return smoothstep(0.,.62,x)*(1.-smoothstep(.64,.93,x))*(.55+.45*f(q*.6+9.));}' +
    'void main(){vec2 u=gl_FragCoord.xy/uTaille;float r=uTaille.x/uTaille.y;vec2 p=vec2(u.x*r,u.y),l=vec2(uL.x*r,uL.y);' +
    'float d=length((p-l)*vec2(.72,1.)),bain=exp(-d*d*1.9),bas=smoothstep(.95,-.2,u.y);vec3 c=mix(uA,uB,bas*.5+bain*.18);' +
    'vec2 k=p*.95+vec2(uP*.35,-uP*.55);float e=.007;vec3 fil=vec3(plis(k-e,uP),plis(k,uP),plis(k+e,uP));fil*=fil;' +
    'c+=fil*(bain*.85+.05+bas*.1)*mix(uB,vec3(1.),.42)*.95;' +
    'c=uMax*(1.-exp(-c/uMax*1.12));c+=(h(gl_FragCoord.xy)-.5)/200.;sortie=vec4(c,1.);}';   /* uMax : plafond de clarté, pour que le texte garde un contraste d'au moins 4,5 où que soit la lumière */
  function rvb(x) { return [1, 3, 5].map(function (i) { return parseInt(x.slice(i, i + 2), 16) / 255; }); }
  function lumiere(hote, depart, max, progres) {
    var o = toile(hote, hote.firstChild, LUMIERE), fonds = S.racine.dataset.fonds.split(' ').map(rvb), etat = depart.concat([0]), vue = false, sale = true;
    if (!o) return;
    hote.classList.add('est-vivant');
    function rendre(x) {
      etat = x.slice();
      if (!vue || o.perdue) { sale = true; return; }
      sale = false;
      if (o.L !== o.c.clientWidth || o.H !== o.c.clientHeight) o.tailler(1);
      o.utiliser(); var g = o.g;
      g.uniform2f(o.lieu('uTaille'), o.c.width, o.c.height); g.uniform2f(o.lieu('uL'), x[0], 1 - x[1]); g.uniform1f(o.lieu('uP'), x[2]); g.uniform1f(o.lieu('uMax'), max);
      g.uniform3fv(o.lieu('uA'), fonds[0]); g.uniform3fv(o.lieu('uB'), fonds[1]); g.drawArrays(g.TRIANGLES, 0, 3);
    }
    var ressort = S.ressort(etat, 34, 11, rendre, 0.0006), but = etat.slice();
    new window.IntersectionObserver(function (v) { vue = v[v.length - 1].isIntersecting; if (vue && sale) rendre(etat); }, { rootMargin: '10%' }).observe(hote);
    hote.addEventListener('pointermove', function (e) { if (e.pointerType !== 'mouse') return; var r = hote.getBoundingClientRect(); but[0] = borne((e.clientX - r.left) / r.width, 0, 1); but[1] = borne((e.clientY - r.top) / r.height, 0, 1); ressort.vers(but); }, { passive: true });
    S.auDefilement(function () { var p = progres(but); if (p !== but[2]) { but[2] = p; ressort.vers(but); } });
    window.addEventListener('resize', function () { sale = true; if (vue) window.requestAnimationFrame(function () { rendre(etat); }); }, { passive: true });
    o.partie = function () { hote.classList.remove('est-vivant'); }; o.refaite = function () { hote.classList.add('est-vivant'); rendre(etat); };
  }

  /* ---------- 3. Le bord du verre prend la lumière ---------- */
  function bords() {
    var pieces = S.$$('.capsule, .verre'), prevu = 0, x = 0, y = 0;
    if (!window.matchMedia('(hover: hover)').matches) return;
    S.racine.classList.add('bords-vifs');
    window.addEventListener('pointermove', function (e) {
      x = e.clientX; y = e.clientY;
      if (!prevu) prevu = window.requestAnimationFrame(function () {
        prevu = 0;
        pieces.map(function (p) { return p.getClientRects().length ? p.getBoundingClientRect() : null; }).forEach(function (r, i) {
          if (!r || r.bottom < 0 || r.top > window.innerHeight) return;
          pieces[i].style.setProperty('--lx', (x - r.left).toFixed(0) + 'px'); pieces[i].style.setProperty('--ly', (y - r.top).toFixed(0) + 'px');
        });
      });
    }, { passive: true });
  }

  /* après le premier affichage : le texte et les images passent d'abord */
  function demarrer() {
    if (veut('goutte')) goutte();
    if (veut('lumiere')) {
      var accueil = $('#accueil'), contact = $('#contact');
      lumiere($('#lentille'), [0.16, 0.8], 0.42, function (but) { var p = borne(window.scrollY / Math.max(1, accueil.offsetHeight - window.innerHeight), 0, 1.2); but[0] = 0.16 + 0.68 * lisse(0.45, 1.1, p); return p * 1.6; });
      lumiere(contact, [0.78, 0.22], 0.31, function () { return borne(1 - contact.getBoundingClientRect().top / window.innerHeight, 0, 1) * 0.7 + 2; });
    }
    if (veut('bords')) bords();
  }
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(function () { (window.requestIdleCallback || window.setTimeout)(demarrer); });
}());
