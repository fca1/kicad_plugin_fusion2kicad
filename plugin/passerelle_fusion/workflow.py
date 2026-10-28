"""Préparation par fichiers et ouverture dans un éditeur IPC isolé."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
from .service import create_from_brd


def validate_source(brd):
    path = Path(brd)
    if not path.is_file() or path.suffix.lower() not in ('.brd', '.fbrd'):
        raise ValueError('Sélectionner un fichier source Fusion .brd ou .fbrd.')
    return path


def prepare_board(runtime, job, brd=''):
    brd = validate_source(brd)
    project, message = create_from_brd(runtime, brd, job)
    metadata = {'brd': str((project.parent.parent/'sources/original.brd').resolve()),
                'source_input': str(brd.resolve())}
    project.with_suffix('.fusion.json').write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    board = project.with_suffix('.kicad_pcb').resolve()
    if not board.is_file():
        raise ValueError('Carte préparée introuvable : '+str(board))
    message += ('\nPCB à ouvrir : '+str(board)+'\n'
                'La passerelle ouvre le PCB dans un éditeur autonome.\n'
                'Routez avec l’outil de votre choix, puis relancez la passerelle depuis la carte routée.')
    (project.parent/'README.txt').write_text(message, encoding='utf-8')
    # La notice garde le détail ; le résultat utilisateur reste lisible.
    warnings = []
    for filename in ('rapport_regles.json', 'rapport_source.json', 'rapport_import.json'):
        path = project.parent/filename
        if path.is_file():
            report = json.loads(path.read_text(encoding='utf-8'))
            warnings.extend(report.get('warnings', []))
    count = len(set(str(w) for w in warnings))
    summary = 'PCB prêt.\n'+str(board)
    if count:
        summary += f'\n{count} avertissement(s) à consulter : '+str(project.parent/'README.txt')
    return dict(ok=True, target=str(board), message=summary)


def open_board(runtime, target):
    """Démarrer la même installation KiCad sans hériter de la session IPC."""
    board = Path(target).with_suffix('.kicad_pcb').resolve()
    executable = runtime.cli.with_name('pcbnew.exe' if os.name == 'nt' else 'pcbnew')
    if not executable.is_file():
        raise ValueError('Éditeur PCB introuvable : '+str(executable))
    if not board.is_file():
        raise ValueError('Carte préparée introuvable : '+str(board))
    env = {key: value for key, value in os.environ.items()
           if key.upper() not in ('KICAD_API_SOCKET', 'KICAD_API_TOKEN')}
    # Le serveur Windows est un pipe, mais KiCad 10.0.7 teste un fichier pour
    # éviter les collisions. Isoler TEMP avant le démarrage évite de dépendre
    # d'un témoin global ou de l'ordre de lancement des autres éditeurs.
    session = tempfile.mkdtemp(prefix='fusion-pcb-')
    env.update(TEMP=session, TMP=session, TMPDIR=session)
    try:
        return subprocess.Popen([str(executable), str(board)], env=env,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except Exception:
        os.rmdir(session)
        raise
    # Ne pas supprimer le répertoire en fermant le plugin : l'éditeur et son
    # canal continuent à vivre. Le répertoire reste temporaire, propre à lui.
