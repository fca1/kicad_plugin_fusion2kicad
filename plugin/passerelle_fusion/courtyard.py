"""Déduire les contours manquants de la géométrie locale réellement importée."""
import json
import math
import re
import uuid

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union

from .core.kicad_routage_vers_fusion import field, nodes, parse


def point(shape, key):
    return tuple(map(float, field(shape, key)[:2]))


def arc_points(start, mid, end):
    # Reconstituer le cercle en coordonnées relatives. Inclure les extrêmes
    # cardinaux dans l'échantillonnage pour obtenir une enveloppe exacte.
    x, y = start
    u, v = mid[0]-x, mid[1]-y
    w, z = end[0]-x, end[1]-y
    det = 2*(u*z-v*w)
    if abs(det) < 1e-14:
        raise ValueError('arc dégénéré')
    cx = x + ((u*u+v*v)*z-(w*w+z*z)*v)/det
    cy = y + (u*(w*w+z*z)-w*(u*u+v*v))/det
    angle = lambda p: math.atan2(p[1]-cy, p[0]-cx)
    first = angle(start)
    sweep = (angle(end)-first) % math.tau
    if (angle(mid)-first) % math.tau > sweep:
        sweep -= math.tau
    direction = 1 if sweep > 0 else -1
    count = max(1, math.ceil(abs(sweep)/math.radians(5)))
    steps = {abs(sweep)*i/count for i in range(1,count)}
    for i in range(4):
        step = (direction*(i*math.pi/2-first)) % math.tau
        if 0 < step < abs(sweep):
            steps.add(step)
    radius = math.hypot(x-cx,y-cy)
    return [start, *((cx+radius*math.cos(first+direction*s),
                      cy+radius*math.sin(first+direction*s)) for s in sorted(steps)), end]


def drawing(fp, layer):
    paths, ink_bounds = [], []
    curved = False
    for shape in fp:
        if not isinstance(shape,list) or field(shape,'layer') != [layer]:
            continue
        kind = shape[0]
        if kind == 'property':
            continue  # Les textes mobiles ne définissent pas le corps.
        if kind == 'fp_text':
            if layer.endswith('.SilkS') and shape[1]=='user' and shape[2] not in ('${REFERENCE}','${VALUE}'):
                raise ValueError('texte fixe de sérigraphie à vérifier')
            continue
        if kind == 'fp_line':
            path = LineString([point(shape,'start'),point(shape,'end')])
        elif kind == 'fp_rect':
            path = box(*point(shape,'start'),*point(shape,'end')).boundary
        elif kind == 'fp_circle':
            center = Point(point(shape,'center'))
            radius = center.distance(Point(point(shape,'end')))
            path = center.buffer(radius).boundary
            curved = True
        elif kind == 'fp_arc':
            path = LineString(arc_points(*(point(shape,k) for k in ('start','mid','end'))))
            curved = True
        elif kind == 'fp_poly':
            pts = field(shape,'pts')
            if not pts or any(p[0]!='xy' for p in pts):
                raise ValueError('polygone courbe non reconnu')
            polygon = Polygon([tuple(map(float,p[1:3])) for p in pts])
            if not polygon.is_valid:
                raise ValueError('polygone graphique invalide')
            path = polygon.boundary
        else:
            raise ValueError('primitive graphique non reconnue : '+kind)
        if path.is_empty or not path.is_simple or path.length == 0:
            raise ValueError('tracé graphique dégénéré')
        paths.append(path)
        stroke = field(shape,'stroke',[])
        half = float(field(stroke,'width',['0'])[0])/2
        x0,y0,x1,y1 = path.bounds
        ink_bounds.append((x0-half,y0-half,x1+half,y1+half))
    return paths, ink_bounds, curved


def outer(paths):
    if not paths:
        return None
    lines = unary_union(paths)
    faces = list(polygonize(lines))
    if not faces:
        return None
    body = unary_union(faces)
    if body.geom_type != 'Polygon' or not body.buffer(.000005).covers(lines):
        raise ValueError('contours disjoints ou tracé extérieur ambigu')
    return Polygon(body.exterior)


def infer(fp, side):
    fab, _, curved = drawing(fp,side+'.Fab')
    silk, ink, silk_curved = drawing(fp,side+'.SilkS')
    body = outer(fab)
    if body is None:
        body = outer(silk)
        if body is None:
            raise ValueError('aucun contour fermé Fab ou sérigraphie')
        # Un simple point de broche 1 hors du centre ne justifie pas
        # de créer à lui seul un courtyard.
        pads = [Point(point(p,'at')) for p in nodes(fp,'pad') if p[2]!='np_thru_hole']
        if not pads or not body.covers(unary_union(pads).centroid):
            raise ValueError('contour de sérigraphie non identifiable comme corps')
        if fab and not body.buffer(.000005).covers(unary_union(fab)):
            raise ValueError('dessin Fab ouvert débordant du contour de sérigraphie')
        curved = silk_curved
    x0,y0,x1,y1 = body.bounds
    # Les traits et points de sérigraphie incluent leur demi-largeur.
    # Pour un débordement ou une courbe, produire une enveloppe englobante ;
    # un contour polygonal sans débordement conserve ses sommets.
    for left,top,right,bottom in ink:
        x0,y0,x1,y1 = min(x0,left),min(y0,top),max(x1,right),max(y1,bottom)
    # Un point peut dépasser un bord oblique ou concave tout en restant
    # à l'intérieur de la boîte du corps sur X et Y.
    ink_outside = any(not body.covers(box(*bounds)) for bounds in ink)
    if curved or ink_outside:
        body = box(x0,y0,x1,y1)
    return list(body.exterior.coords)


def add_courtyards(content, footprints, elements):
    additions, skipped, edges = {}, {}, {}
    for ref,fp in footprints.items():
        if ref not in elements:
            continue
        side = {'F.Cu':'F','B.Cu':'B'}[field(fp,'layer')[0]]
        layer = side+'.CrtYd'
        if any(isinstance(n,list) and field(n,'layer')==[layer] for n in fp):
            continue
        try:
            ring = infer(fp,side)
        except ValueError as exc:
            skipped[ref] = str(exc)
            continue
        points = [(round(x,6),round(y,6)) for x,y in ring]
        pairs = list(zip(points,points[1:]))
        if any(a==b for a,b in pairs) or not Polygon(points).is_valid:
            skipped[ref] = 'contour dégénéré à la précision KiCad'
            continue
        additions[ref] = layer
        edges[ref] = pairs
    if not additions:
        return content, additions, skipped

    def insert(match):
        ref = json.loads(match['ref'])
        if ref not in additions:
            return match[0]
        lines = [f'{match["indent"]}(fp_line (start {x:.6f} {y:.6f}) (end {u:.6f} {v:.6f}) '
                 f'(stroke (width 0.05) (type solid)) (layer "{additions[ref]}") '
                 f'(uuid "{uuid.uuid4()}"))\n' for (x,y),(u,v) in edges[ref]]
        return ''.join(lines)+match[0]

    # Insérer uniquement les nouveaux segments dans le fichier natif. Les
    # coordonnées sont déjà locales et reflétées par l'importeur pour Bottom.
    content = re.sub(r'^(?P<indent>[ \t]*)\(property\s+"Reference"\s+(?P<ref>"(?:\\.|[^"\\])*")',
                     insert, content, flags=re.MULTILINE)
    for fp in nodes(parse(content),'footprint'):
        ref = next((p[2] for p in nodes(fp,'property') if p[1]=='Reference'),None)
        if ref in additions:
            actual = [(point(n,'start'),point(n,'end')) for n in nodes(fp,'fp_line')
                      if field(n,'layer') == [additions[ref]]]
            if actual != edges[ref]:
                raise ValueError(f'{ref} : échec de relecture du contour {additions[ref]}')
    return content, additions, skipped
