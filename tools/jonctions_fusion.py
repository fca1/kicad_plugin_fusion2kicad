"""Jonctions explicites sans extension du cuivre : disques inscrits et axes.

Une liaison est admise seulement si toute sa capsule est dans le disque
garanti d'un pad/via. Les pistes sont découpées au point de raccordement.
Les cas non prouvés restent inchangés ; ce module n'est pas un autorouteur.
"""
import math

EPS = 0.000002


def point(p):
    return tuple(round(float(x), 6) for x in p)


def projection(p, a, b):
    d = [b[i]-a[i] for i in (0, 1)]
    den = sum(x*x for x in d)
    t = max(0., min(1., sum((p[i]-a[i])*d[i] for i in (0, 1))/den))
    return point([a[i]+t*d[i] for i in (0, 1)])


def normalize(wires, anchors):
    cuts = [{point(w['start']), point(w['end'])} for w in wires]
    links, seen = [], set()
    for a in anchors:
        center = point(a['at'])
        for i, w in enumerate(wires):
            if a['net'] != w['net'] or w['layer'] not in a['layers']:
                continue
            q = projection(center, w['start'], w['end'])
            distance = math.dist(center, q)
            if distance <= EPS:
                cuts[i].add(center)
                continue
            # La largeur est conservée : pas de petit fil sous le minimum DRC.
            width = w['width']
            container = None
            if math.hypot(distance, width/2) > a['radius'] + EPS/2:
                # Le centre du via peut être à l'intérieur d'une grosse piste.
                # Une liaison respectant la classe tient alors dans la capsule
                # de cette piste, même si elle ne tient pas dans le petit via.
                width = a.get('min_width', w['width'])
                if distance + width/2 > w['width']/2 - EPS: continue
                container = w
            key = (a['net'], w['layer'], center, q)
            cuts[i].add(q)
            if key not in seen:
                seen.add(key)
                link = dict(net=w['net'], layer=w['layer'], width=width,
                            start=list(center), end=list(q), anchor=a, endpoint_wire=w)
                if container: link['container_wire'] = container
                links.append(link)
    # Deux pastilles/vias de même net peuvent se recouvrir sans centres liés.
    # Chaque demi-capsule doit tenir dans son disque ; c'est plus restrictif
    # qu'une simple intersection visuelle, donc aucun saut dans l'air possible.
    for i, a in enumerate(anchors):
        for b in anchors[:i]:
            if a['net'] != b['net']: continue
            distance = math.dist(a['at'],b['at'])
            if distance <= EPS: continue
            for layer in set(a['layers']) & set(b['layers']):
                widths = [w['width'] for w in wires if w['net']==a['net'] and w['layer']==layer]
                if not widths: continue
                width = min(widths)
                if distance/2+width/2 > min(a['radius'],b['radius'])-EPS: continue
                links.append(dict(net=a['net'],layer=layer,width=width,
                                  start=list(point(a['at'])),end=list(point(b['at'])),
                                  anchor=a,second_anchor=b))
    # Une intersection d'axes doit être un sommet partagé, même si elle se
    # situe au milieu des deux segments (Fusion ne déduit pas tous les contacts).
    for i, a in enumerate(wires):
        p, q = a['start'], a['end']
        u = [q[j]-p[j] for j in (0, 1)]
        for j in range(i):
            b = wires[j]
            if (a['net'], a['layer']) != (b['net'], b['layer']):
                continue
            r, s = b['start'], b['end']
            v = [s[k]-r[k] for k in (0, 1)]
            cross = u[0]*v[1]-u[1]*v[0]
            if abs(cross) < 1e-12:
                for x in (p, q):
                    if math.dist(x, projection(x, r, s)) < EPS: cuts[j].add(point(x))
                for x in (r, s):
                    if math.dist(x, projection(x, p, q)) < EPS: cuts[i].add(point(x))
                continue
            delta = [r[k]-p[k] for k in (0, 1)]
            t = (delta[0]*v[1]-delta[1]*v[0])/cross
            z = (delta[0]*u[1]-delta[1]*u[0])/cross
            if 0 <= t <= 1 and 0 <= z <= 1:
                x = point([p[k]+t*u[k] for k in (0, 1)])
                cuts[i].add(x); cuts[j].add(x)
    result = []
    for w, pts in zip(wires, cuts):
        ordered = sorted(pts, key=lambda p: math.dist(w['start'], p))
        for a, b in zip(ordered, ordered[1:]):
            if math.dist(a, b) > EPS:
                result.append(dict(w, start=list(a), end=list(b)))
    result.extend({k:v for k,v in link.items() if k not in ('anchor','second_anchor','container_wire','endpoint_wire')} for link in links)
    return result, links
