"""Préparation par fichiers ; ouverture manuelle dans l’éditeur choisi."""
from pathlib import Path
import json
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
    # IPC ne sait pas ouvrir un autre document dans le GUI de KiCad 10.
    # Laisser le menu natif gérer le remplacement et les changements non enregistrés.
    message += ('\nPCB à ouvrir : '+str(board)+'\n'
                'Copiez le chemin du PCB, fermez ce dialogue, puis utilisez Fichier > Ouvrir '
                'dans l’éditeur courant si cette commande est disponible.\n'
                'Si KiCad demande d’enregistrer la carte courante, choisissez selon votre travail.\n'
                'Aucune autre fenêtre PCB n’est lancée par la passerelle.\n'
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
