"""Validation du retour sur copie locale importée ; abandon en fin de test."""
import importlib.util
import json
from pathlib import Path
import adsk.core
import adsk.electron


def run(_context: str):
    root = Path(__file__).resolve().parents[2]
    case = _context if _context in ('november_tiny', 'november_tiny_zone', 'november_tiny_replace') else 'november_validation'
    if _context == 'november_rollback':
        case = 'november_tiny'
    folder = root/'.local'/case
    manifest = folder/'resultat/retour_fusion.json'
    spec = importlib.util.spec_from_file_location('november_engine_test', root/'fusion/PasserelleNovember/engine.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    if _context == 'november_grouped':
        original_batch = engine.run_batch
        engine.run_batch = lambda board, commands: original_batch(board, ['\n'.join(commands)])
    elif _context == 'november_rollback':
        original_batch = engine.run_batch
        engine.run_batch = lambda board, commands: original_batch(
            board, commands+['NOVEMBER_INVALID_COMMAND;'] if len(commands)>1 else commands)
    elif _context == 'november_command_probe':
        # Diagnostic sur copie seulement : les transactions sont séparées pour
        # identifier la commande lente. Ne jamais utiliser ce mode en production.
        original_batch = engine.run_batch
        def traced_batch(board, commands):
            for index, command in enumerate(commands):
                (folder/'single_command.json').write_text(json.dumps(dict(index=index, command=command, state='started')))
                result = original_batch(board, [command])
                (folder/'single_command.json').write_text(json.dumps(dict(index=index, command=command, state='finished', result=result)))
                if not result['success']:
                    return result
            return result
        engine.run_batch = traced_batch
    if _context in ('november_grouped', 'november_rollback', 'november_command_probe'):
        engine.run_script = lambda board, commands, folder: engine.run_batch(board, commands)
    app = adsk.core.Application.get()
    previous = app.activeDocument
    doc = app.importManager.importToNewDocument(app.importManager.createElectronicsImportOptions(
        str(folder/'original.brd')))
    if doc is None:
        raise RuntimeError('Copie de validation non ouverte')
    try:
        board = adsk.electron.Board.cast(app.activeProduct)
        before = engine.routing_snapshot(board, adsk.electron.Units)
        result = engine.apply_return(board, manifest, adsk.electron.Units)
        (folder/'native_snapshot.json').write_text(json.dumps(engine.routing_snapshot(board, adsk.electron.Units), indent=2), encoding='utf-8')
        (folder/'native_result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(json.dumps({k:v for k,v in result.items() if k != 'results'}))
        if _context == 'november_rollback':
            if result['success'] or not result['rolled_back'] or engine.routing_snapshot(board, adsk.electron.Units) != before:
                raise RuntimeError('Le rollback ne restitue pas le cuivre initial')
            print('Cuivre initial restauré, égalité du relevé avant/après.')
            return
        if not result['success'] or not result['verified']:
            raise RuntimeError('Retour natif non validé, consulter native_result.json')
    finally:
        doc.close(False)
        if previous:
            previous.activate()
