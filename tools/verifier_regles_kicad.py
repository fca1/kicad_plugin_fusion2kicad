"""Relire par IPC les classes effectives du projet préparé, sans router.

Ouvrir la copie dans KiCad puis fournir --socket (ou KICAD_API_SOCKET).
Les règles DRC personnalisées ne sont pas assimilées aux valeurs de classe.
"""
import argparse
import json
import os
from pathlib import Path


def verify(folder, name, socket_path=None):
    from kipy import KiCad
    from kipy.proto.common.types import DocumentType
    socket_path = socket_path or os.environ.get('KICAD_API_SOCKET')
    if not socket_path:
        raise ValueError('Indiquer le socket IPC de l’éditeur de la copie à vérifier.')
    client = KiCad(socket_path=socket_path, client_name='fusion2kicad.verify', timeout_ms=10000)
    documents = client.get_open_documents(DocumentType.DOCTYPE_PCB)
    if len(documents) != 1:
        raise ValueError('Une seule carte doit être exposée par cet éditeur.')
    board = client.get_board()
    expected = (folder/(name+'.kicad_pcb')).resolve()
    actual = Path(board.document.board_filename)
    if not actual.is_absolute():
        actual = Path(board.document.project.path)/actual
    if actual.resolve() != expected:
        raise ValueError('Le socket IPC ne correspond pas à la carte préparée.')
    report = json.loads((folder/'rapport_regles.json').read_text(encoding='utf-8'))
    effective = board.get_netclass_for_nets(board.get_nets())
    classes = {row['class']: row['after'] for row in report['classes']}
    keys = ('track_width', 'clearance', 'via_diameter', 'via_drill')
    for assignment in report['assignments']:
        net = assignment['pattern']
        if net not in effective:
            raise ValueError('Net absent de KiCad : '+net)
        for key in keys:
            value = getattr(effective[net], key)
            wanted = classes[assignment['netclass']][key]
            if value is None or abs(value/1e6-wanted) > 1e-6:
                raise ValueError(f'KiCad : {net}/{key} {value} nm != {wanted} mm')
    result = dict(kicad_version=client.get_version().full_version,
        nets_checked=len(report['assignments']), values_checked_per_net=len(keys),
        kicad_effective_classes_match=True, transport='IPC', routing_executed=False)
    (folder/'verification_lecture_regles.json').write_text(
        json.dumps(result, indent=2)+'\n', encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--name', required=True)
    parser.add_argument('--socket')
    args = parser.parse_args()
    print(json.dumps(verify(args.folder, args.name, args.socket), indent=2))
