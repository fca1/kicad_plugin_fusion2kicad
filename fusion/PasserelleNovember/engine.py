"""Retour natif novembre. Bibliothèque standard seule dans le Python de Fusion."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import tempfile


def items(collection):
    return [collection.item(i) for i in range(collection.count)]


def quoted_path(path):
    path = str(Path(path).resolve()).replace('\\', '/')
    if any(c in path for c in "'\r\n;"):
        raise ValueError('Chemin non pris en charge : '+path)
    return "'"+path+"'"


def run_batch(board, commands):
    batch = board.createCommandInput()
    batch.stopOnError = True
    batch.rollbackOnError = True
    batch.addRange(commands)
    result = board.executeCommands(batch)
    return dict(success=result.success, rolled_back=result.rolledBack,
                started=result.startedCommandCount,
                results=[dict(index=r.commandIndex, command=r.command, status=int(r.status))
                         for r in items(result.commandResults)],
                messages=[dict(index=m.commandIndex, text=m.text, severity=int(m.severity))
                          for m in items(result.messages)])


def layer_tokens(board):
    layers = {}
    for layer in items(board.layers):
        if layer.name not in ('Top', 'Bottom', 'Pads', 'Vias'):
            continue
        if layer.name in layers:
            raise ValueError('Couche ambiguë : '+layer.name)
        layers[layer.name] = layer.number
    if layers.get('Bottom') == 304 and layers.get('Top') == 1:
        return dict(TOP='ct', BOTTOM='cb', PADS='cp', VIAS='cv', VIA_BOTTOM='64')
    if layers.get('Bottom') == 16 and layers.get('Top') == 1:
        return dict(TOP='1', BOTTOM='16', PADS='17', VIAS='18', VIA_BOTTOM='16')
    raise ValueError('Numérotation des couches non validée pour ce PCB')


def routing_snapshot(board, units):
    layers = {l.number: l.name for l in items(board.layers)}
    wires, vias, zones = [], [], []
    for signal in items(board.signals):
        for w in items(signal.wires):
            if layers.get(w.layer) not in ('Top', 'Bottom'):
                continue
            wires.append(dict(net=signal.name, layer=layers[w.layer], width=units.u2mm(w.width),
                              curve=w.curve, start=[units.u2mm(w.x1), units.u2mm(w.y1)],
                              end=[units.u2mm(w.x2), units.u2mm(w.y2)]))
        for v in items(signal.vias):
            vias.append(dict(net=signal.name, at=[units.u2mm(v.x), units.u2mm(v.y)],
                             drill=units.u2mm(v.drill), diameter=units.u2mm(v.diameter),
                             start=v.start, end=v.end))
        for p in items(signal.polyPours):
            zones.append(dict(net=signal.name, layer=layers[p.layer], width=units.u2mm(p.width),
                              isolate=units.u2mm(p.isolate), thermals=p.thermals, orphans=p.orphans,
                              rank=p.rank,
                              edges=[[units.u2mm(w.x1), units.u2mm(w.y1), units.u2mm(w.x2),
                                      units.u2mm(w.y2), w.curve] for w in items(p.wires)]))
    return dict(wires=wires, vias=vias, zones=zones)


def covered(segment, candidates, tolerance=0.00001):
    """Couverture des axes, insensible à la fusion/découpe des segments colinéaires."""
    a, b = segment['start'], segment['end']
    length = math.dist(a, b)
    if length <= tolerance:
        raise ValueError('Segment nul ou trop court à vérifier')
    ux, uy = (b[0]-a[0])/length, (b[1]-a[1])/length
    intervals = []
    for other in candidates:
        points = other['start'], other['end']
        if any(abs((p[0]-a[0])*uy-(p[1]-a[1])*ux) > tolerance for p in points):
            continue
        intervals.append(sorted((p[0]-a[0])*ux+(p[1]-a[1])*uy for p in points))
    end = 0.
    for lo, hi in sorted(intervals):
        if hi < -tolerance:
            continue
        if lo > end+tolerance:
            break
        end = max(end, hi)
        if end >= length-tolerance:
            return True
    return False


def verify_routing(report, snapshot, before):
    names = report['source_layer_names']
    expected = [dict(w, layer=names[str(w['layer'])]) for w in report['fusion_segments']]
    actual = snapshot['wires']
    if any(w['curve'] != 0 for w in actual):
        raise ValueError('Arc inattendu après import')
    def key(w):
        return w['net'], w['layer'], round(w['width'], 6)
    # Vérification dans les deux sens : aucune perte ni cuivre supplémentaire.
    for source, target in ((expected, actual), (actual, expected)):
        groups = {}
        for w in target:
            groups.setdefault(key(w), []).append(w)
        for w in source:
            if not covered(w, groups.get(key(w), [])):
                raise ValueError('Routage non conforme : '+str(key(w)))
    def via_key(v):
        return (v['net'], *[round(x, 6) for x in v['at']], round(v['drill'], 6), round(v['diameter'], 6))
    if Counter(map(via_key, report['vias'])) != Counter(map(via_key, snapshot['vias'])):
        raise ValueError('Vias non conformes après import')
    if any(v['start'] != 1 or v['end'] not in (16, 64, 304) for v in snapshot['vias']):
        raise ValueError('Via non traversant après import')
    if report.get('preserve_fusion_zones') or not report['zones']:
        if snapshot['zones'] != before['zones']:
            raise ValueError('Polygones à conserver modifiés')
    else:
        if len(report['zones']) != len(snapshot['zones']):
            raise ValueError('Nombre de zones différent après import')
        for z in report['zones']:
            matches = [p for p in snapshot['zones'] if p['net'] == z['net'] and p['layer'] == names[str(z['layer'])]]
            if len(matches) != 1:
                raise ValueError('Net/couche de zone différent')
            p = matches[0]
            if p['thermals'] != z['thermals'] or p['orphans'] != z['orphans'] or p['rank'] != z['rank']:
                raise ValueError('Réglages de zone différents')
            if any(abs(p[k]-z[k]) > .00001 for k in ('width', 'isolate')):
                raise ValueError('Dimensions de zone différentes')
            expected_edges = [dict(start=a, end=b) for a,b in zip(z['vertices'], z['vertices'][1:]+z['vertices'][:1])]
            real_edges = [dict(start=e[:2], end=e[2:4]) for e in p['edges']]
            if any(e[4] != 0 for e in p['edges']) or any(not covered(e, real_edges) for e in expected_edges) or any(not covered(e, expected_edges) for e in real_edges):
                raise ValueError('Contour de zone différent après import')


def apply_return(board, manifest, units):
    """Appelé sur le thread Fusion. Aucun callback UI entre garde et application."""
    manifest = Path(manifest).resolve()
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if data.get('schema') != 1:
        raise ValueError('Format de retour inconnu')
    report = data['report']
    if set(report['layer_mapping']) != {'F.Cu', 'B.Cu'}:
        raise ValueError('Le retour natif est limité aux PCB deux couches validés')
    guard = manifest.parent/data['guard']
    if guard.resolve().parent != manifest.parent or hashlib.sha256(guard.read_bytes()).hexdigest() != data['guard_sha256']:
        raise ValueError('Contrôle préalable absent ou altéré')
    tokens = layer_tokens(board)
    commands = []
    for line in data['commands']:
        for name, value in tokens.items():
            line = line.replace('@'+name+'@', value)
        if '@' in line:
            raise ValueError('Couche non résolue')
        commands.append(line)
    before = routing_snapshot(board, units)
    with tempfile.TemporaryDirectory(prefix='fusion-november-') as tmp:
        receipt = Path(tmp)/'controle.txt'
        preflight = run_batch(board, ['RUN '+quoted_path(guard)+' '+quoted_path(receipt)+';'])
        # Un reçu absent, ancien ou non OK ne donne jamais permission d'écrire.
        if not preflight['success'] or not receipt.is_file() or receipt.read_text(encoding='utf-8') != 'OK':
            detail = receipt.read_text(encoding='utf-8') if receipt.is_file() else 'Aucun reçu de validation produit'
            raise ValueError('Import annulé : '+detail)
        result = run_batch(board, ['SET CONFIRM YES;']+commands)
    result['verified'] = False
    if result['success']:
        after = routing_snapshot(board, units)
        try:
            verify_routing(report, after, before)
            result['verified'] = True
        except ValueError as error:
            # Ne jamais annoncer une annulation pour un contrôle postérieur au lot.
            result['verification_error'] = str(error)
    return result
