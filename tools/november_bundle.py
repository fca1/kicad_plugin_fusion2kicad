"""Livrable pour l'exécuteur Python Fusion, sans dupliquer les gardes cuivre ULP."""
import hashlib
import json


def write_bundle(folder, ulp, commands, report):
    # L'API Python expose le diamètre brut, pas le cuivre effectif par couche.
    # Garder le contrôle ULP éprouvé, exécuté seul et vérifié par un reçu neuf.
    # Son code de sortie n'est PAS propagé par executeCommands en 2707.1.23.
    prefix = ulp[:ulp.index('output(scriptPath, "wt") {')]
    code = ['void bridgeError(string message) {',
            '  output(argv[1], "wt") { printf("%s", message); }', '}']
    code += [line.replace('dlgMessageBox(', 'bridgeError(') for line in prefix]
    if report.get('replaced_polygons'):
        code.append('board(B) { clrgroup(B); B.signals(S) { S.polyPours(P) { P.wires(W) setgroup(W); } } }')
    code += ['output(argv[1], "wt") { printf("OK"); }', 'exit(0);']
    guard = '\n'.join(code)+'\n'
    filename = 'controle_november.ulp'
    (folder/filename).write_text(guard, encoding='ascii')
    payload = dict(schema=3 if report.get("moves") else 2 if report.get('labels') else 1, guard=filename,
                   guard_sha256=hashlib.sha256((folder/filename).read_bytes()).hexdigest(),
                   commands=[line for line in commands if not line.startswith('#')],
                   report=report)
    (folder/'retour_fusion.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
