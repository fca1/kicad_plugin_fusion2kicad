"""Import EAGLE isolé : ne jamais remplacer la carte ouverte dans l'éditeur."""
from pathlib import Path
import json
import re

from .courtyard import add_courtyards
from .core.kicad_routage_vers_fusion import parse, nodes, field
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import fnmatch


def validate_import_layers(parsed):
    """La CLI peut réussir tout en écrivant UNDEFINED : relire chaque objet.

    Conserver les sélecteurs de couches KiCad des pads (*.Cu, F&B.Cu, etc.),
    mais refuser tout nom sans correspondance dans les couches déclarées.
    """
    declared = {entry[1] for entry in field(parsed, 'layers') if isinstance(entry, list) and len(entry) > 1}
    issues = []

    def visit(node, context='carte'):
        if not isinstance(node, list) or not node:
            return
        if node[0] == 'footprint':
            context = next((p[2] for p in nodes(node, 'property') if p[1] == 'Reference'), str(node[1]))
        if node[0] in ('layer', 'layers'):
            for name in (node[1:2] if node[0] == 'layer' else node[1:]):
                if isinstance(name, list):
                    continue  # Table de déclaration, pas une affectation d'objet.
                if name == 'F&B.Cu':
                    valid = {'F.Cu', 'B.Cu'} <= declared
                else:
                    valid = any(fnmatch.fnmatchcase(layer, name) for layer in declared)
                if not valid:
                    issues.append(f'{context} : couche {name}')
        for child in node[1:]:
            if isinstance(child, list):
                visit(child, context)

    visit(parsed)
    return sorted(set(issues))


def find_cli(runtime):
    return runtime.cli


def import_board(runtime, brd, inputs):
    """Créer une carte et un projet neuf, avec rapports conservés en cas d'échec."""
    tree = ET.parse(brd)
    root = tree.find('./drawing/board')
    if root is None or not root.findall('./elements/element'):
        raise ValueError('Sélectionner un BRD XML EAGLE contenant une carte et des composants.')
    cli = find_cli(runtime)
    options = dict(capture_output=True, text=True, encoding='utf-8', errors='replace',
                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    version = subprocess.run([str(cli), '--version'], timeout=15, **options)
    if version.returncode or version.stdout.strip().split('.')[0] not in ('10', '11'):
        raise ValueError('L’import automatique nécessite kicad-cli version 10 ou 11.')
    snapshot = inputs/'carte.kicad_pcb'
    report_path = inputs/'rapport_import.json'
    command = [str(cli), 'pcb', 'import', '--format', 'eagle', '--report-format', 'json',
               '--report-file', str(report_path), '-o', str(snapshot), str(brd)]
    try:
        result = subprocess.run(command, timeout=180, **options)
    except subprocess.TimeoutExpired as error:
        raise ValueError('Import BRD interrompu après 180 secondes ; aucun résultat validé.') from error
    (inputs/'import.log').write_text(result.stdout+'\n'+result.stderr, encoding='utf-8')
    if result.returncode or not snapshot.is_file() or not report_path.is_file():
        raise ValueError(f'Import BRD échoué. Consulter {inputs / "import.log"}')
    report = json.loads(report_path.read_text(encoding='utf-8-sig'))
    if report.get('errors'):
        raise ValueError(f'L’importeur signale des erreurs. Consulter {report_path}')

    # EAGLE accepte "G", KiCad l'annote "G0". Rétablir le nom source seulement
    # si l'origine et la position prouvent cette transformation particulière.
    elements = {e.get('name'):e for e in root.findall('./elements/element')}
    content = snapshot.read_text(encoding='utf-8')
    parsed = parse(content)
    layer_issues = validate_import_layers(parsed)
    report['layer_validation'] = {'errors': layer_issues}
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    if layer_issues:
        raise ValueError('Couches KiCad non définies après import :\n- ' + '\n- '.join(layer_issues)
                         + '\nRapport : ' + str(report_path))
    footprints = {next((p[2] for p in nodes(fp, 'property') if p[1] == 'Reference'), ''):fp
                  for fp in nodes(parsed, 'footprint')}
    renames = []
    for name, element in elements.items():
        if name in footprints:
            continue
        candidate = footprints.get(name+'0') if name+'0' not in elements else None
        if candidate is None:
            raise ValueError('Référence source non retrouvée après import : '+name)
        pos = field(candidate, 'at')
        if abs(float(pos[0])-float(element.get('x')))>1e-5 or abs(float(pos[1])+float(element.get('y')))>1e-5:
            raise ValueError('Position incohérente pour la référence réannotée : '+name)
        footprints[name] = footprints.pop(name+'0')
        renames.append({'imported':name+'0', 'source':name})
        pattern = r'(\(property\s+"Reference"\s+)' + re.escape(json.dumps(name+'0', ensure_ascii=False))
        content, count = re.subn(pattern, lambda m:m[1]+json.dumps(name,ensure_ascii=False), content)
        if count != 1:
            raise ValueError('Référence réannotée ambiguë : '+name)
    content, added, skipped = add_courtyards(content, footprints, elements)
    if added or renames:
        snapshot.write_text(content, encoding='utf-8')
    report['courtyards_added'] = added
    report['courtyards_skipped'] = skipped
    if skipped:
        report.setdefault('warnings', []).append(f'Courtyard non déduit pour {len(skipped)} empreinte(s) ; détails par référence dans rapport_import.json.')
    if renames:
        report['reference_restorations'] = renames
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

    # Modèle vierge explicite : aucune dépendance aux réglages du projet ouvert.
    # Les règles Fusion remplacent ensuite les valeurs prises en charge.
    project_path = inputs/'carte.kicad_pro'
    defaults = json.loads(Path(__file__).with_name('default_project.json').read_text(encoding='utf-8'))
    defaults['meta']['filename'] = project_path.name
    project_path.write_text(json.dumps(defaults, indent=2)+'\n', encoding='utf-8')
    return report
