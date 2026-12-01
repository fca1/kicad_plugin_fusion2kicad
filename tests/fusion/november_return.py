"""Validation du retour sur copie locale importée ; abandon en fin de test."""
import importlib.util
import json
from pathlib import Path
import adsk.core
import adsk.electron


def run(_context: str):
    root = Path(__file__).resolve().parents[2]
    case = _context if _context in ('november_tiny', 'november_tiny_zone') else 'november_validation'
    folder = root/'.local'/case
    manifest = folder/'resultat/retour_fusion.json'
    spec = importlib.util.spec_from_file_location('november_engine_test', root/'fusion/PasserelleNovember/engine.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    if _context == 'november_grouped':
        original_batch = engine.run_batch
        engine.run_batch = lambda board, commands: original_batch(board, ['\n'.join(commands)])
    app = adsk.core.Application.get()
    previous = app.activeDocument
    doc = app.importManager.importToNewDocument(app.importManager.createElectronicsImportOptions(
        str(folder/'original.brd')))
    if doc is None:
        raise RuntimeError('Copie de validation non ouverte')
    try:
        board = adsk.electron.Board.cast(app.activeProduct)
        result = engine.apply_return(board, manifest, adsk.electron.Units)
        (folder/'native_result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(json.dumps({k:v for k,v in result.items() if k != 'results'}))
        if not result['success'] or not result['verified']:
            raise RuntimeError('Retour natif non validé, consulter native_result.json')
    finally:
        doc.close(False)
        if previous:
            previous.activate()
