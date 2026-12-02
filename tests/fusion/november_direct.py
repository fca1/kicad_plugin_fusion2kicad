"""Validation du récepteur sur une copie locale, jamais sur le document utilisateur."""
import importlib.util
import json
from pathlib import Path
import sys
import types
import adsk.core
import adsk.electron

KEY = '_november_direct_validation'
ROOT = Path(__file__).resolve().parents[2]


def run(context):
    app = adsk.core.Application.get()
    folder = ROOT/'.local/direct_validation_20261202'
    if context == 'start':
        if KEY in sys.modules:
            raise RuntimeError('Validation déjà active')
        package = ROOT/'.local/direct-package/PasserelleNovember'
        version = json.loads((package/'_version.json').read_text())
        assert not version['dirty']
        state = types.ModuleType(KEY)
        state.previous = app.activeDocument
        state.doc = app.importManager.importToNewDocument(
            app.importManager.createElectronicsImportOptions(str(folder/'source.brd')))
        spec = importlib.util.spec_from_file_location('NovemberDirectTest', package/'PasserelleNovember.py',
                                                     submodule_search_locations=[str(package)])
        state.addin = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = state.addin
        spec.loader.exec_module(state.addin)
        state.addin.run('')
        state.engine = sys.modules['NovemberDirectTest.engine']
        board = adsk.electron.Board.cast(app.activeProduct)
        state.before = state.engine.routing_snapshot(board, adsk.electron.Units)
        state.identity = state.engine.identity_snapshot(board)
        sys.modules[KEY] = state
        print(json.dumps(dict(target=state.doc.name, version=version)))
    elif context in ('unchanged', 'verify', 'finish'):
        state = sys.modules[KEY]
        if app.activeDocument != state.doc:
            raise RuntimeError('La copie de validation doit être active')
        board = adsk.electron.Board.cast(app.activeProduct)
        after = state.engine.routing_snapshot(board, adsk.electron.Units)
        assert state.engine.identity_snapshot(board) == state.identity
        if context == 'unchanged':
            assert after == state.before
            print('Cuivre et contacts inchangés')
        else:
            manifest = Path((folder/'manifest_path.txt').read_text(encoding='utf-8').strip())
            data = json.loads(manifest.read_text(encoding='utf-8'))
            state.engine.verify_routing(data['report'], after, state.before, adsk.electron.Units)
            journal = json.loads((manifest.parent/'application_november.json').read_text(encoding='utf-8'))
            assert journal['result']['verified'] and journal['result']['execution_mode'] == 'scr'
            (folder/'verification.json').write_text(json.dumps(dict(journal=journal,
                wires=len(after['wires']), vias=len(after['vias']), identity_unchanged=True)), encoding='utf-8')
            print((folder/'verification.json').read_text(encoding='utf-8'))
        if context == 'finish':
            state.addin.stop('')
            state.doc.close(False)
            if state.previous:
                state.previous.activate()
            del sys.modules[KEY]
    else:
        raise ValueError('Contexte inconnu')
