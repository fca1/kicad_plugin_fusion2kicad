"""Retour et rollback sur une copie native Bertin, jamais sur le document ouvert."""
import importlib.util
import json
from pathlib import Path
import adsk.core
import adsk.electron


def run(context):
    root = Path(__file__).resolve().parents[2]
    folder = root/'.local/mp2_20261203'
    source = folder/'source.fbrd'
    spec = importlib.util.spec_from_file_location('mp2_engine', root/'fusion/PasserelleNovember/engine.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    rollback = context == 'rollback'
    if rollback:
        native_script = engine.run_script
        def fail_script(board, commands, destination):
            commands = list(commands)
            # Provoquer l'erreur apres une vraie creation de cuivre.
            pos = next(i for i, c in enumerate(commands) if c.startswith('LINE ')) + 1
            commands.insert(pos, 'NOVEMBER_INVALID_COMMAND;')
            return native_script(board, commands, destination)
        engine.run_script = fail_script
    app = adsk.core.Application.get()
    previous = app.activeDocument
    doc = app.importManager.importToNewDocument(app.importManager.createElectronicsImportOptions(str(source)))
    if doc is None:
        raise RuntimeError('Copie non ouverte')
    try:
        board = adsk.electron.Board.cast(app.activeProduct)
        before = engine.routing_snapshot(board, adsk.electron.Units)
        identity = engine.identity_snapshot(board)
        result = engine.apply_return(board, folder/'retour/retour_fusion.json', adsk.electron.Units)
        after = engine.routing_snapshot(board, adsk.electron.Units)
        result.update(identity_preserved=identity == engine.identity_snapshot(board), copper_restored=before == after)
        (folder/('rollback_result.json' if rollback else 'native_result.json')).write_text(json.dumps(result, indent=2), encoding='utf-8')
        assert result['identity_preserved']
        if rollback:
            assert not result['success'] and result['rolled_back'] and result['rollback_verified'] and result['copper_restored']
        else:
            assert result['success'] and result['verified']
        print(json.dumps({k: v for k, v in result.items() if k != 'results'}))
    finally:
        doc.close(False)
        previous.activate()
