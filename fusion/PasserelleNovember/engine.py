"""Retour natif novembre. Bibliothèque standard seule dans le Python de Fusion."""
from collections import Counter
import hashlib
import json
import math
import re
from pathlib import Path
import tempfile
import time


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


def run_script(board, commands, folder):
    """Un seul SCRIPT dans le lot natif conserve le rollback sans le coût par ligne."""
    script = Path(folder)/'application.scr'
    script.write_text('\n'.join(commands)+'\n', encoding='utf-8')
    digest = hashlib.sha256(script.read_bytes()).hexdigest()
    started = time.monotonic()
    result = run_batch(board, ['SCRIPT '+quoted_path(script)+';'])
    result.update(execution_mode='scr', script_sha256=digest, script_commands=len(commands),
                  application_seconds=time.monotonic()-started)
    return result


def layer_tokens(board):
    layers = {}
    board_layers = items(board.layers)
    # Fusion V2 conserve parfois un ancien nom Bottom sur c16, vide,
    # en plus de la face physique cb:304. Ne pas confondre cet alias avec
    # deux couches cuivre utilisees : ce dernier cas reste un refus.
    native_bottom = any(l.name == 'Bottom' and l.number == 304 and
                        getattr(l, 'code', None) == 'cb' for l in board_layers)
    for layer in board_layers:
        if layer.name not in ('Top', 'Bottom', 'Pads', 'Vias'):
            continue
        if (native_bottom and layer.name == 'Bottom' and layer.number == 16
                and getattr(layer, 'code', None) == 'c16' and not layer.used):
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


def identity_snapshot(board):
    """Implantation, connexions et cuivre des contacts doivent rester intacts."""
    result = []
    for element in items(board.elements):
        contacts = []
        for contact in items(element.package.contacts):
            pad, smd = contact.pad, contact.smd
            geometry = (('pad', pad.diameter, pad.drill, int(pad.shape), pad.angle) if pad else
                        ('smd', smd.dx, smd.dy, smd.layer, smd.roundness, smd.angle) if smd else ())
            contacts.append((contact.name, contact.signal, contact.x, contact.y, geometry))
        result.append((element.name, element.package.name, element.x, element.y,
                       element.angle, element.mirror, sorted(contacts)))
    return sorted(result)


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


def verify_routing(report, snapshot, before, units):
    names = report['source_layer_names']
    expected = [dict(w, layer=names[str(w['layer'])]) for w in report['fusion_segments']]
    actual = snapshot['wires']
    if any(w['curve'] != 0 for w in actual):
        raise ValueError('Arc inattendu après import')
    def key(w):
        # Le pas réel vaut 3,125 nm sur la version auditée. Une largeur
        # décimale du fichier KiCad peut se situer entre deux unités Fusion.
        return w['net'], w['layer'], units.mm2u(w['width'])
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
    journal = manifest.parent/'application_november.json'
    started = time.monotonic()
    def stage(name, **details):
        journal.write_text(json.dumps(dict(stage=name, elapsed_seconds=time.monotonic()-started,
                                           **details), ensure_ascii=False, indent=2), encoding='utf-8')
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if data.get('schema') not in (1, 2, 3):
        raise ValueError('Format de retour inconnu')
    report = data['report']
    if set(report['layer_mapping']) != {'F.Cu', 'B.Cu'}:
        raise ValueError('Le retour natif est limité aux PCB deux couches validés')
    guard = manifest.parent/data['guard']
    if guard.resolve().parent != manifest.parent or hashlib.sha256(guard.read_bytes()).hexdigest() != data['guard_sha256']:
        raise ValueError('Contrôle préalable absent ou altéré')
    tokens = layer_tokens(board)
    commands = []
    copper = list(data['commands'])
    labels = report.get('labels', [])
    block = []
    if labels:
        try:
            from .labels_fusion import label_commands, ALIGNMENTS
        except ImportError:
            from tools.labels_fusion import label_commands, ALIGNMENTS
        block = label_commands(labels, report['label_stage'])
        if data['schema'] not in (2, 3) or copper[-len(block)-1:] != block+['RATSNEST;']:
            raise ValueError('Bloc de commandes de textes incohérent')
        del copper[-len(block)-1:-1]
    moves = report.get('moves', [])
    if bool(moves) != (data['schema'] == 3):
        raise ValueError('Version du plan de déplacement incohérente')
    if moves:
        try:
            from .labels_fusion import move_commands
        except ImportError:
            from tools.labels_fusion import move_commands
        expected = move_commands(moves)
        # Après RIPUP et avant le nouveau cuivre. Ne jamais étendre la liste
        # générale des commandes à un MOVE arbitraire du manifeste.
        pos = next(i for i,line in enumerate(copper) if line.startswith(('LAYER ', 'RATSNEST;', 'SET POLYGON_')))
        start = pos-len(expected)
        if start < 1 or copper[start:pos] != expected or 'GRID MM;' not in copper[:start]:
            raise ValueError('Bloc de déplacements incohérent')
        del copper[start:pos]
    for line in copper:
        for name, value in tokens.items():
            line = line.replace('@'+name+'@', value)
        if '@' in line:
            raise ValueError('Couche non résolue')
        # Le fichier de données ne donne pas accès aux commandes générales
        # (RUN, SCRIPT, WRITE…). Chaque entrée est une unique commande de cuivre.
        if line.count(';') != 1 or not line.endswith(';') or '\n' in line or '\r' in line:
            raise ValueError('Commande multiple ou mal formée')
        if not re.match(r'^(GRID MM;|DISPLAY (?:ct|1) |SET (?:WIRE_BEND 2|POLYGON_RATSNEST ON);|CHANGE (?:STYLE Continuous|STOP OFF|DRILL [0-9.]+'
                        r'|POUR SOLID|THERMALS OFF|ORPHANS (?:ON|OFF)|RANK 1|ISOLATE [0-9.]+);|'
                        r'RIPUP \'[^\'\\;]+\';|LAYER (?:ct|cb|1|16);|(?:LINE|VIA|POLYGON) \'[^\'\\;]+\' |RATSNEST;|DELETE \(>0 0\);)', line):
            raise ValueError('Commande hors périmètre : '+line)
        if line == 'DELETE (>0 0);' and not report.get('replaced_polygons'):
            raise ValueError('Suppression sans polygones contrôlés')
        commands.append(line)
    if moves:
        commands[start:start] = expected
    if block:
        commands[-1:-1] = block
    def label_snapshot():
        # Inclure les deux attributs, même si seul l'un est détaché par REPOSITION.
        refs = {row['ref'] for row in labels}
        return {(el.name, a.name):(a.text.x, a.text.y, a.text.size, a.text.angle,
                                    a.text.align, a.text.mirror, a.text.spin, a.text.layer)
                for el in items(board.elements) if el.name in refs for a in items(el.attributes)
                if a.name in ('NAME', 'VALUE') and a.text}
    initial_labels = label_snapshot() if labels else {}
    before = routing_snapshot(board, units)
    identity = identity_snapshot(board)
    # Les contacts du package sont locaux dans adsk.electron. Seule
    # l'origine de l'élément doit changer dans le relevé d'identité.
    planned = {m['ref']:m for m in moves}
    expected_identity = []
    for ref, package, x, y, *rest in identity:
        if ref in planned:
            plan = planned.pop(ref)
            if any(abs(v-units.mm2u(mm)) > 1 for v,mm in zip((x,y),plan['origin'])):
                raise ValueError('Origine différente : '+ref)
            x, y = map(units.mm2u, plan['target'])
        expected_identity.append((ref, package, x, y, *rest))
    moved_refs = {m['ref'] for m in moves}
    if planned or (moves and any(el.locked for el in items(board.elements) if el.name in moved_refs)):
        raise ValueError('Composant absent ou verrouillé')
    stage('controle_preliminaire')
    with tempfile.TemporaryDirectory(prefix='fusion-november-') as tmp:
        receipt = Path(tmp)/'controle.txt'
        preflight = run_batch(board, ['RUN '+quoted_path(guard)+' '+quoted_path(receipt)+';'])
        # Un reçu absent, ancien ou non OK ne donne jamais permission d'écrire.
        if not preflight['success'] or not receipt.is_file() or receipt.read_text(encoding='utf-8') != 'OK':
            detail = receipt.read_text(encoding='utf-8') if receipt.is_file() else 'Aucun reçu de validation produit'
            stage('refuse', error=detail)
            raise ValueError('Import annulé : '+detail)
        stage('application', mode='scr', commands=len(commands)+1)
        # Le fichier n'existe qu'après validation ; il reste vivant jusqu'au
        # retour synchrone de SCRIPT, puis le répertoire temporaire est nettoyé.
        result = run_script(board, ['SET CONFIRM YES;']+commands, tmp)
    stage('relecture', batch_success=result['success'], rolled_back=result['rolled_back'])
    result['verified'] = False
    result['rollback_verified'] = False
    after = routing_snapshot(board, units)
    identity_after = identity_snapshot(board)
    if result['success']:
        try:
            if identity_after != expected_identity:
                raise ValueError('Composants, contacts ou nets modifiés après import')
            result['moves_verified'] = len(moves)
            verify_routing(report, after, before, units)
            if labels:
                elements = {el.name:el for el in items(board.elements)}
                for row in labels:
                    text = next((a.text for a in items(elements[row['ref']].attributes)
                                 if a.name == row['name']), None)
                    if text is None or any(abs(actual-units.mm2u(mm)) > 1 for actual,mm in
                            zip((text.x,text.y,text.size), (*row['xy'],row['size']))) or (
                            abs((text.angle-row['angle']+180)%360-180) > .001 or
                            text.align != ALIGNMENTS.index(row['align']) or text.mirror != row['mirror'] or text.spin != row['spin']):
                        raise ValueError(f"Texte non conforme après relecture : {row['ref']}>{row['name']}")
                result['labels_verified'] = len(labels)
            result['verified'] = True
        except ValueError as error:
            # Ne jamais annoncer une annulation pour un contrôle postérieur au lot.
            result['verification_error'] = str(error)
    elif result['rolled_back']:
        result['rollback_verified'] = after == before and identity_after == identity and (not labels or label_snapshot() == initial_labels)
        if not result['rollback_verified']:
            result['verification_error'] = 'Rollback annoncé mais cuivre ou contacts différents du relevé initial'
    stage('termine', result=result)
    return result
