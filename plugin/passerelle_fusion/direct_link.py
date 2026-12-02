"""Liaison locale par session ; aucun accès réseau ni commande Fusion extérieure."""
from pathlib import Path
import hashlib
import json
import os
import time
import uuid


def root_path():
    return Path(os.environ['LOCALAPPDATA'])/'PasserelleNovemberDirect'


def write_json(path, data):
    path = Path(path)
    temp = path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    temp.replace(path)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def claim_path(manifest):
    return Path(manifest).parent/'envoi_fusion_claim.json'


def claim(manifest, request_id):
    # Création exclusive : deux dialogues/processus ne peuvent appliquer le même
    # retour. Le marqueur reste après erreur ou arrêt brutal : ne jamais rejouer
    # une transaction dont le résultat est incertain.
    with claim_path(manifest).open('x', encoding='utf-8') as stream:
        json.dump(dict(id=request_id, sha256=digest(manifest), time=time.time()), stream)


def discover(root=None):
    root = Path(root) if root else root_path()
    sessions = []
    for path in root.glob('*/session.json'):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            if data['protocol']==1 and data['id']==path.parent.name and 0 <= time.time()-data['heartbeat'] < 5:
                sessions.append((path.parent, data))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    if len(sessions) != 1:
        raise ValueError('Aucune session Fusion disponible : démarrer PasserelleNovember.' if not sessions
                         else 'Plusieurs sessions Fusion disponibles : fermer les sessions non ciblées.')
    return sessions[0]


def submit(manifest, root=None):
    manifest = Path(manifest).resolve()
    if claim_path(manifest).exists():
        raise ValueError('Ce retour a déjà été pris en charge. Contrôler son résultat ; préparer un nouveau retour si nécessaire.')
    folder, session = discover(root)
    ident = uuid.uuid4().hex
    request = dict(id=ident, session=session['id'], token=session['token'],
                   manifest=str(manifest), sha256=digest(manifest), deadline=time.time()+180)
    write_json(folder/(ident+'.request'), request)
    return dict(folder=str(folder), id=ident, deadline=request['deadline'])


def response(pending):
    path = Path(pending['folder'])/(pending['id']+'.response')
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding='utf-8'))
            if isinstance(data, dict) and isinstance(data.get('message'), str) and isinstance(data.get('ok'), bool):
                return data
    except (OSError, ValueError):
        pass  # Une erreur de lecture ne doit pas neutraliser le délai maximal.
    if time.time()>pending['deadline']:
        return dict(ok=False, message='Délai dépassé : contrôler Fusion et application_november.json. Aucune relance automatique.')
    return None
