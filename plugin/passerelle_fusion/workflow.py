"""Préparation par fichiers et ouverture indépendante, sans autorouteur imposé."""
from pathlib import Path
import json
import os
import subprocess
import sys
from .import_board import find_cli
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
    message += '\nRoutez avec l’outil de votre choix, puis ouvrez la passerelle dans l’éditeur de la carte routée.'
    (project.parent/'README.txt').write_text(message, encoding='utf-8')
    return dict(ok=True, target=str(project), message=message, open_board=True)


def open_board(runtime, project):
    board = Path(project).with_suffix('.kicad_pcb')
    editor = find_cli(runtime).with_name('pcbnew.exe' if sys.platform == 'win32' else 'pcbnew')
    if not board.is_file() or not editor.is_file():
        raise ValueError('Carte ou éditeur introuvable pour l’ouverture automatique.')
    # KiCad 10 ne permet pas d'ouvrir une autre carte par IPC. Un nouvel éditeur
    # protège la carte courante. Ne pas propager l'identité IPC du parent.
    environment = os.environ.copy()
    for key in ('KICAD_API_SOCKET', 'KICAD_API_TOKEN', 'PASSERELLE_FUSION_KRT_BOARD'):
        environment.pop(key, None)
    return subprocess.Popen([str(editor), str(board)], env=environment,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
