"""Isoler les raccords N$18 sur copie sans rejouer toute la carte."""
import importlib.util
import json
from pathlib import Path
import adsk.core
import adsk.electron


def run(_context: str):
    root = Path(__file__).resolve().parents[2]
    folder = root/'.local/november_validation'
    data = json.loads((folder/'resultat/retour_fusion.json').read_text(encoding='utf-8'))
    spec = importlib.util.spec_from_file_location('precision_engine', root/'fusion/PasserelleNovember/engine.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    app = adsk.core.Application.get()
    previous = app.activeDocument
    doc = app.importManager.importToNewDocument(app.importManager.createElectronicsImportOptions(str(folder/'original.brd')))
    try:
        board = adsk.electron.Board.cast(app.activeProduct)
        top = engine.layer_tokens(board)['TOP']
        commands = ['GRID MM;', 'SET WIRE_BEND 2;', 'LAYER '+top+';']
        commands += [c for c in data['commands'] if "'N$18'" in c]
        result = engine.run_batch(board, commands)
        actual = [w for w in engine.routing_snapshot(board, adsk.electron.Units)['wires'] if w['net']=='N$18']
        (folder/'precision_result.json').write_text(json.dumps(dict(batch=result, actual=actual), indent=2))
        report = dict(data['report'], fusion_segments=[w for w in data['report']['fusion_segments'] if w['net']=='N$18'], vias=[], zones=[])
        snapshot = dict(wires=actual, vias=[], zones=[])
        engine.verify_routing(report, snapshot, snapshot, adsk.electron.Units)
        print(json.dumps(dict(success=result['success'], verified=True, wires=len(actual))))
    finally:
        doc.close(False)
        if previous:
            previous.activate()
