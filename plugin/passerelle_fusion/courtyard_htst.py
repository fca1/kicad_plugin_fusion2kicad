"""Contour de placement validé de l'empreinte HTST utilisée sur la carte Bertin."""
from copy import deepcopy
from collections import Counter
import xml.etree.ElementTree as ET

from .core.kicad_routage_vers_fusion import field, nodes

PACKAGE = 'HTST-105-01-XX-DV-A'
# Sommets locaux du rectangle extérieur tDocu. Le rectangle du corps, plus
# petit, ainsi que les autres dessins documentaires restent sur Fab.
CORNERS = ((-11.36, 6.97), (11.36, 6.97), (11.36, -7.53), (-11.36, -7.53))


def import_source(tree, brd, inputs):
    board = tree.find('./drawing/board')
    elements = [e for e in board.findall('./elements/element') if e.get('package') == PACKAGE]
    libraries = {e.get('library') for e in elements}
    edges = {frozenset((pt, CORNERS[i-1])) for i, pt in enumerate(CORNERS)}
    added = {}
    for library in board.findall('./libraries/library'):
        if library.get('name') not in libraries:
            continue
        package = library.find(f"./packages/package[@name='{PACKAGE}']")
        if package is None or any(n.get('layer') == '39' for n in package):
            continue  # Un courtyard déjà défini par la bibliothèque est prioritaire.
        wires = []
        found = set()
        for wire in package.findall("wire[@layer='51']"):
            edge = frozenset((float(wire.get('x'+i)), float(wire.get('y'+i))) for i in ('1','2'))
            if not float(wire.get('curve', '0')) and edge in edges:
                wires.append(wire)
                found.add(edge)
        if found != edges or len(wires) != 4:
            raise ValueError(f'{PACKAGE} : rectangle extérieur documenté absent ou ambigu dans {library.get("name")}.')
        for wire in wires:
            duplicate = deepcopy(wire)
            # Ces numéros sont ceux du BRD d'échange pour l'importeur KiCad.
            # L'importeur applique lui-même la rotation et le miroir de chaque instance.
            duplicate.set('layer', '39')
            package.append(duplicate)
        for e in elements:
            if e.get('library') == library.get('name'):
                added[e.get('name')] = 'B' if 'M' in e.get('rot','') else 'F'
    if not added:
        return brd, added
    target = inputs/'import_courtyard.brd'
    tree.write(target, encoding='utf-8', xml_declaration=True)
    return target, added


def verify_import(footprints, added):
    for ref, side in added.items():
        fp = footprints[ref]
        # Comparer les segments réels importés, indépendamment de leur ordre et
        # de leur orientation. L'arrondi natif peut atteindre un nanomètre.
        def edges(layer):
            return [tuple(sorted(tuple(round(float(v),5) for v in field(n,key))
                                 for key in ('start','end'))) for n in nodes(fp,'fp_line')
                    if field(n,'layer') == [layer]]
        courtyard = edges(side+'.CrtYd')
        fab = edges(side+'.Fab')
        vertices = Counter(p for edge in courtyard for p in edge)
        if (len(courtyard) != 4 or len(set(courtyard)) != 4 or len(vertices) != 4
                or set(vertices.values()) != {2} or not set(courtyard).issubset(fab)):
            raise ValueError(f'{ref} : contour {side}.CrtYd ouvert ou différent du dessin Fab.')
        xs, ys = zip(*vertices)
        if abs(max(xs)-min(xs)-22.72) > .00002 or abs(max(ys)-min(ys)-14.50) > .00002:
            raise ValueError(f'{ref} : dimensions du contour extérieur incorrectes.')
