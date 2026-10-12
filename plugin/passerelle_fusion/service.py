"""Instantané de la carte ouverte et opérations locales, sans serveur HTTP."""
from pathlib import Path
import contextlib
import io
import json
import shutil
import uuid

from .core.regles_fusion_kicad import transfer
from .core.kicad_routage_vers_fusion import main as convert
from .core.verifier_script_routage import check


def run_command(folder):
    """L'ULP déjà présent vérifie la cible puis génère et applique le SCR."""
    # Path choisit WindowsPath ou PosixPath selon l'OS du plugin.
    path = str((Path(folder)/'carte_fusion_pistes_vias.ulp').resolve())
    return "RUN '" + path.replace("'", "''") + "';"


def run(pcbnew, board, brd, destination, rules):
    brd = Path(brd).resolve()
    if not brd.is_file() or brd.suffix.lower() != '.brd':
        raise ValueError('Sélectionner le BRD XML Fusion source.')
    if not board or not board.GetFileName():
        raise ValueError('Ouvrir une carte KiCad avec un nom de fichier.')
    if not pcbnew.GetBuildVersion().startswith('10.'):
        raise ValueError('Cette version du plugin nécessite KiCad 10.')
    source = Path(board.GetFileName()).resolve()
    # Un dossier neuf conserve les instantanés audités sans écraser un projet.
    job = Path(destination).resolve()/('fusion_'+uuid.uuid4().hex[:12])
    inputs, output = job/'sources', job/'resultat'
    inputs.mkdir(parents=True)
    shutil.copy2(brd, inputs/'original.brd')
    snapshot = inputs/'carte.kicad_pcb'
    # PCB_IO_MGR.Save sérialise l'état en mémoire sans SaveBoard (qui peut
    # changer le nom de la carte). L'original, même non enregistré, reste ouvert.
    pcbnew.PCB_IO_MGR.Save(pcbnew.PCB_IO_MGR.KICAD_SEXP, str(snapshot), board)
    if board.GetFileName() != str(source) and Path(board.GetFileName()).resolve() != source:
        raise RuntimeError('Le nom de la carte a changé pendant la capture.')
    if rules:
        if not source.with_suffix('.kicad_pro').is_file():
            raise ValueError('Enregistrer d’abord un projet KiCad (.kicad_pro) associé à cette carte.')
        project = inputs/'carte.kicad_pro'
        pcbnew.GetSettingsManager().SaveProjectCopy(str(project), board.GetProject())
        if not project.is_file():
            raise ValueError('KiCad n’a pas produit la copie de ses paramètres de projet.')
        dru = source.with_suffix('.kicad_dru')
        copied_dru = inputs/'carte.kicad_dru'
        if dru.exists(): shutil.copy2(dru, copied_dru)
        report = transfer(inputs/'original.brd', snapshot, project, output,
                          'carte_fusion', copied_dru if dru.exists() else None)
        target = output/'carte_fusion.kicad_pro'
        message = (f"{len(report['classes'])} classes, {len(report['assignments'])} nets.\n"
                   'Ouvrir le projet généré pour router avec ces règles dans KRT.\n'
                   'Les règles non traduites et les majorations sont dans le rapport.\n')
        message += '\n'.join(f"{c['class']} : piste {c['after']['track_width']:g} mm ; clearance {c['after']['clearance']:g} mm" for c in report['classes'])+'\n\n'
        if report['modern_rules']['rules']:
            message += 'Minima DRC des pistes : '+', '.join(
                f"{c['class']} {c['track_width_minimum']:g} mm" for c in report['classes'])+'\n'
            message += 'Transfert moderne partiel : consulter le rapport et les avertissements.\n' if not report['modern_rules']['complete'] else 'Règles modernes présentes traitées ; autres limites dans le rapport.\n'
        message += '\n'.join(report.get('warnings', []))
    else:
        # En préparation : le clic dans KiCad ne déclenche aucune action Fusion.
        with contextlib.redirect_stdout(io.StringIO()):
            convert([str(snapshot),str(inputs/'original.brd'),'--output',str(output),
                     '--name','carte_fusion'])
            check(output)
        report = json.loads((output/'rapport_conversion.json').read_text(encoding='utf-8'))
        target = output
        message = (f"{report['segments_kicad']} segments source, {report['vias_kicad']} vias, {report['zones_kicad']} zone cuivre.\n"
                   f"{len(report['junctions'])} liaisons explicites contenues dans le cuivre.\n"
                   'Copier la commande RUN ci-dessous et la valider dans le PCB cible ouvert dans Fusion.\n'
                   'Elle vérifie la carte, génère le script et applique les pistes, vias et zones prises en charge.\n'
                   'Le routage des nets concernés est remplacé. Contrôler ensuite le DRC Fusion.\n'
                   'Les contacts non prouvés restent inchangés. Application 4/6 couches non prise en charge.')
        if report['zones_kicad']:
            message += ('\nLa zone conserve son contour, son net, son isolation et ses connexions directes. '
                        'Fusion recalcule le cuivre avec ses règles : vérifier le remplissage et le DRC. '
                        'La cible doit être sans polygone ; une seconde application est refusée pour éviter les doublons.')
        (output/'README.txt').write_text(message, encoding='utf-8')
    (job/'capture.json').write_text(json.dumps({'carte_ouverte':str(source),
        'kicad':pcbnew.GetBuildVersion(),'snapshot_inclut_modifications_non_enregistrees':True,
        'source_originale_enregistree':False},ensure_ascii=False,indent=2),encoding='utf-8')
    return target, message
