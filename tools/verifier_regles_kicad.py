"""Relire les règles avec KiCad et le lecteur du KRT installé, sans router.

Exécuter avec le Python fourni par KiCad ; passer --krt vers son répertoire.
Ce contrôle charge une copie en mémoire et n'enregistre jamais le PCB.
"""
import argparse
import atexit
import json
from pathlib import Path
import sys


def verify(folder, name, krt):
    import pcbnew
    report = json.loads((folder/'rapport_regles.json').read_text(encoding='utf-8'))
    project_path = str((folder/(name+'.kicad_pro')).resolve())
    pcb_path = str((folder/(name+'.kicad_pcb')).resolve())
    manager = pcbnew.GetSettingsManager()
    if not manager.LoadProject(project_path):
        raise ValueError('KiCad ne charge pas le projet généré.')
    project = manager.GetProject(project_path)
    if project is None: raise ValueError('Projet KiCad introuvable après chargement.')
    # KiCad possède un verrou même en lecture : libérer le projet sans sauvegarde,
    # y compris lorsqu'une assertion interrompt le contrôle.
    atexit.register(manager.UnloadProject, project, False)
    board = pcbnew.LoadBoard(pcb_path)
    board.SetProject(project)
    settings = board.GetDesignSettings().m_NetSettings
    if settings is None: raise ValueError('KiCad ne charge pas les classes du projet.')
    classes = {c['class']:c['after'] for c in report['classes']}
    getters = {'track_width':'GetTrackWidth','clearance':'GetClearance','via_diameter':'GetViaDiameter','via_drill':'GetViaDrill'}
    for assignment in report['assignments']:
        effective = settings.GetEffectiveNetClass(assignment['pattern'])
        for key, method in getters.items():
            actual = getattr(effective,method)()/1e6
            expected = classes[assignment['netclass']][key]
            if abs(actual-expected)>1e-6:
                raise ValueError(f"KiCad : {assignment['pattern']} {key} {actual} != {expected}")
    sys.path.insert(0,str(krt/'py_router'))
    import list_nets
    design = list_nets.read_design_rules(pcb_path)
    for assignment in report['assignments']:
        cls = list_nets.resolve_net_class(assignment['pattern'],design)
        if cls != assignment['netclass']: raise ValueError('Affectation KRT différente.')
        for key, expected in classes[cls].items():
            if abs(design['classes'][cls][key]-expected)>1e-6:
                raise ValueError(f'KRT : valeur différente pour {cls}/{key}')
    result = {'kicad_version':pcbnew.GetBuildVersion(), 'krt_version':(krt/'VERSION').read_text().strip(),
              'nets_checked':len(report['assignments']), 'values_checked_per_net':len(getters),
              'kicad_effective_classes_match':True,'krt_reader_matches':True,
              'routing_executed':False,'gui_dialog_checked':False}
    (folder/'verification_lecture_regles.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--name',required=True)
    ap.add_argument('--krt',required=True,type=Path)
    args = ap.parse_args()
    verify(args.folder,args.name,args.krt)
