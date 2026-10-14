"""Interface locale de conversion. Bibliothèque standard Python, aucune dépendance.

Le moteur tourne dans un processus séparé par conversion : ses erreurs ne
bloquent pas le serveur et une limite de temps borne les fichiers pathologiques.
Les noms et chemins des uploads ne sont jamais utilisés comme chemins système.
"""
import argparse
import base64
import binascii
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import subprocess
import sys
import threading
import uuid
from urllib.parse import urlsplit
import zipfile

ROOT = Path(__file__).resolve().parent
MAX_FILE = 8 * 1024 * 1024
MAX_BODY = 45 * 1024 * 1024


class ConversionError(ValueError):
    pass


def transfer_rules(payload, jobs_root):
    from tools.regles_fusion_kicad import transfer
    if not isinstance(payload, dict):
        raise ConversionError('Requête invalide.')
    name = payload.get('name', 'carte')
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', name):
        raise ConversionError('Nom de livrable invalide.')
    if not payload.get('dru') and payload.get('no_custom_rules') is not True:
        raise ConversionError('Fournissez le .kicad_dru ou confirmez son absence.')
    data = {}
    for key, ext in [('brd','.brd'),('kicad','.kicad_pcb'),('project','.kicad_pro'),('dru','.kicad_dru')]:
        upload = payload.get(key)
        if key == 'dru' and not upload:
            continue
        if not isinstance(upload, dict) or not isinstance(upload.get('name'), str) or not upload['name'].lower().endswith(ext):
            raise ConversionError(f'Sélectionnez un fichier {ext}.')
        try:
            raw = base64.b64decode(upload.get('data', ''), validate=True)
        except (ValueError, TypeError, binascii.Error) as error:
            raise ConversionError(f'Contenu {ext} invalide.') from error
        if not raw or len(raw) > MAX_FILE:
            raise ConversionError('Chaque fichier doit contenir entre 1 octet et 8 Mio.')
        data[key] = (ext, raw)
    job_id = uuid.uuid4().hex
    directory = jobs_root/job_id
    inputs, output = directory/'inputs', directory/'output'
    inputs.mkdir(parents=True)
    paths = {}
    for key, (ext, raw) in data.items():
        paths[key] = inputs/('source'+ext)
        paths[key].write_bytes(raw)
    try:
        report = transfer(paths['brd'], paths['kicad'], paths['project'], output, name, paths.get('dru'))
    except (ValueError, AssertionError, IndexError, KeyError, TypeError, AttributeError) as error:
        raise ConversionError(str(error) or 'Fichiers incompatibles.') from error
    except Exception as error:
        # Les parseurs XML/JSON ne doivent pas transformer un fichier refusé en 500.
        import xml.etree.ElementTree as ET
        if isinstance(error, ET.ParseError):
            raise ConversionError('BRD XML invalide.') from error
        raise
    files = [name+'.kicad_pcb', name+'.kicad_pro', name+'.kicad_dru', 'rapport_regles.json', 'README.md']
    with zipfile.ZipFile(output/'livrables.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for filename in files:
            archive.write(output/filename, filename)
    files.append('livrables.zip')
    (directory/'ready.json').write_text(json.dumps(files), encoding='utf-8')
    return {'id':job_id, 'name':name, 'report':report,
            'downloads':{f:f'/api/jobs/{job_id}/{f}' for f in files}}


def run_tool(arguments):
    result = subprocess.run([sys.executable, '-X', 'utf8', *map(str, arguments)],
                            cwd=ROOT, capture_output=True, encoding='utf-8', timeout=60)
    if result.returncode:
        # Une erreur de données est présentée sans chemin interne ni traceback.
        lines = result.stderr.strip().splitlines()
        for index, line in enumerate(lines):
            if line.startswith(('AssertionError:', 'ValueError:')):
                label = '\n'.join([line.partition(':')[2].strip(), *lines[index+1:]]).strip()
                if label:
                    raise ConversionError(label)
        raise ConversionError('Fichier incompatible ou incomplet. Vérifiez les deux sources : KiCad 10 à nets nommés, BRD XML EAGLE, 2/4/6 couches, sans arcs ni zones. Le retour 4/6 couches nécessite le mode préparation.')


def convert(payload, jobs_root):
    if not isinstance(payload, dict):
        raise ConversionError('Requête invalide.')
    options = payload.get('options', {})
    if not isinstance(options, dict):
        raise ConversionError('Options invalides.')
    name = options.get('name', 'carte')
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', name):
        raise ConversionError('Nom : 1 à 64 lettres/chiffres, tirets ou underscores.')
    action = options.get('action', 'prepare')
    policy = options.get('via_policy', 'warn')
    preserve = options.get('preserve_mask', True)
    if action not in ('prepare', 'execute') or policy not in ('warn', 'strict') or type(preserve) is not bool:
        raise ConversionError('Options non reconnues.')
    data = {}
    for key, ext in [('kicad', '.kicad_pcb'), ('brd', '.brd')]:
        upload = payload.get(key)
        if not isinstance(upload, dict) or not isinstance(upload.get('name'), str) or not upload['name'].lower().endswith(ext):
            raise ConversionError(f'Sélectionnez un fichier {ext}.')
        try:
            raw = base64.b64decode(upload.get('data', ''), validate=True)
        except (ValueError, TypeError, binascii.Error):
            raise ConversionError(f'Contenu {ext} invalide.') from None
        if not raw or len(raw) > MAX_FILE:
            raise ConversionError('Chaque fichier doit contenir entre 1 octet et 8 Mio.')
        data[key] = raw
    job_id = uuid.uuid4().hex
    directory = jobs_root / job_id
    inputs, output = directory/'inputs', directory/'output'
    inputs.mkdir(parents=True)
    (inputs/'route.kicad_pcb').write_bytes(data['kicad'])
    (inputs/'original.brd').write_bytes(data['brd'])
    args = [ROOT/'tools/kicad_routage_vers_fusion.py', inputs/'route.kicad_pcb', inputs/'original.brd', '--output', output, '--name', name]
    if action == 'prepare':
        args.append('--prepare-only')
    if policy == 'strict':
        args.append('--strict-via-options')
    if not preserve:
        args.append('--no-preserve-via-mask')
    run_tool(args)
    run_tool([ROOT/'tools/verifier_script_routage.py', output])
    report = json.loads((output/'rapport_conversion.json').read_text(encoding='utf-8'))
    verification = json.loads((output/'verification_script.json').read_text(encoding='utf-8'))
    warnings = report['via_fabrication_flags_not_transferred']
    notice = f'''# {name} — retour du routage dans Fusion

Vérification locale : conservation des pistes source et preuves des raccords ajoutés.
Les raccords réduits entièrement recouverts ne changent pas le cuivre réel.
Le DRC Fusion reste nécessaire après application.

Ouvrir le PCB 2D correspondant au BRD fourni et lancer {report['ulp_filename']}
avec Automatiser → Exécuter ULP. Le dossier du lanceur doit être accessible en écriture.

Action choisie : {'générer le SCR sans application ; le lancer ensuite manuellement dans le PCB' if action == 'prepare' else 'générer puis exécuter le SCR dans Fusion'}.
Le routage des {len(report['replaced_nets'])} nets du rapport sera remplacé :
{report['segments_kicad']} segments et {report['vias_kicad']} vias.
Le schéma et les positions des composants restent inchangés.

Vérification hors Fusion réussie. ULP non compilé/exécuté par le serveur.
Après application, vérifier RATSNEST et lancer le DRC dans Fusion.
Masque des vias : {'ouvertures forcées originales conservées' if preserve else 'règles de masque Fusion, sans ouverture forcée conservée'}.
Les paramètres capping/filling de {len(warnings)} vias ne sont pas transférés.
Voir les positions et nets dans rapport_conversion.json.

Les sources sont conservées localement sur le serveur et leurs SHA-256 sont
dans le rapport. L'archive téléchargée ne contient pas les sources CAO.
commandes_audit.txt contient des marqueurs de couches : ce n'est pas un SCR exécutable.
'''
    (output/'README.md').write_text(notice, encoding='utf-8')
    with (output/'README.md').open('a',encoding='utf-8') as stream:
        stream.write('\n'+'\n'.join('Avertissement : '+w for w in report.get('warnings',[]))+'\n')
    files = [report['ulp_filename'], 'README.md', 'rapport_conversion.json', 'verification_script.json', 'commandes_audit.txt']
    if (output/'diagnostic_jonctions.json').is_file(): files.append('diagnostic_jonctions.json')
    with zipfile.ZipFile(output/'livrables.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for filename in files:
            archive.write(output/filename, filename)
    # Le manifeste n'est écrit qu'après succès de la conversion ET de la vérification.
    # Les téléchargements ne peuvent donc jamais exposer un livrable partiel.
    files.append('livrables.zip')
    (directory/'ready.json').write_text(json.dumps(files), encoding='utf-8')
    return {'id': job_id, 'name': name, 'report': report, 'verification': verification,
            'downloads': {f: f'/api/jobs/{job_id}/{f}' for f in files}}


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=8765, jobs_root=None):
        self.jobs_root = Path(jobs_root or ROOT/'.local/jobs').resolve()
        self.slots = threading.BoundedSemaphore(2)
        result = subprocess.run(['git','rev-parse','--short','HEAD'], cwd=ROOT, capture_output=True, text=True)
        self.revision = result.stdout.strip() or 'non-committe'
        super().__init__(('127.0.0.1', port), Handler)


class Handler(BaseHTTPRequestHandler):
    server_version = 'KRTFusion/1.0'

    def setup(self):
        super().setup()
        self.connection.settimeout(90)

    def allowed(self):
        # Un service local ne doit pas accepter les requêtes d'un site tiers.
        hosts = {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}
        origin = self.headers.get('Origin')
        if self.headers.get('Host') not in hosts or (origin and origin not in {'http://'+h for h in hosts}):
            self.json_response(403, {'error':'Accès réservé à cette interface locale.'})
            return False
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            self.json_response(403, {'error':'Origine non autorisée.'})
            return False
        return True

    def respond(self, code, data, content_type, filename=None):
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        if filename:
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(data)

    def json_response(self, code, value):
        self.respond(code, json.dumps(value, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')

    def do_GET(self):
        if not self.allowed():
            return
        path = urlsplit(self.path).path
        static = {'/':'index.html', '/app.js':'app.js', '/style.css':'style.css'}
        if path in static:
            file = ROOT/'web'/static[path]
            return self.respond(200, file.read_bytes(), (mimetypes.guess_type(file)[0] or 'text/plain')+'; charset=utf-8')
        if path == '/api/health':
            return self.json_response(200, {'ok':True, 'revision':self.server.revision})
        if path == '/api/example':
            value = {}
            for key, file in [('kicad','route.kicad_pcb'),('brd','original.brd')]:
                value[key] = {'name':file, 'data':base64.b64encode((ROOT/'inputs/cube_pcb1'/file).read_bytes()).decode('ascii')}
            return self.json_response(200, value)
        match = re.fullmatch(r'/api/jobs/([0-9a-f]{32})/([A-Za-z0-9_.-]+)', path)
        if match:
            job, filename = match.groups()
            directory = self.server.jobs_root/job
            manifest = directory/'ready.json'
            if manifest.is_file() and filename in json.loads(manifest.read_text(encoding='utf-8')):
                file = directory/'output'/filename
                return self.respond(200, file.read_bytes(), mimetypes.guess_type(file)[0] or 'application/octet-stream', filename)
        self.json_response(404, {'error':'Ressource introuvable.'})

    def do_POST(self):
        if not self.allowed():
            return
        if self.path not in ('/api/convert', '/api/rules'):
            return self.json_response(404, {'error':'Ressource introuvable.'})
        if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            return self.json_response(415, {'error':'Un contenu JSON est attendu.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_BODY:
            self.close_connection = True
            return self.json_response(413, {'error':'Requête vide ou trop volumineuse (8 Mio par fichier).'} )
        if not self.server.slots.acquire(blocking=False):
            self.close_connection = True
            return self.json_response(429, {'error':'Deux conversions sont déjà en cours. Réessayez dans un instant.'})
        try:
            payload = json.loads(self.rfile.read(length))
            operation = transfer_rules if self.path == '/api/rules' else convert
            self.json_response(200, operation(payload, self.server.jobs_root))
        except (ConversionError, json.JSONDecodeError, UnicodeDecodeError) as error:
            self.json_response(422, {'error':str(error)})
        except subprocess.TimeoutExpired:
            self.json_response(422, {'error':'Le délai de conversion est dépassé. Vérifiez la taille et le format des sources.'})
        except Exception as error:
            print(f'Erreur serveur : {type(error).__name__}: {error}', file=sys.stderr)
            self.json_response(500, {'error':'La conversion a échoué. Consultez le journal du serveur.'})
        finally:
            self.server.slots.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    with LocalServer(args.port) as server:
        print(f'Script KRT → Fusion : http://127.0.0.1:{server.server_port} (commit {server.revision})', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
