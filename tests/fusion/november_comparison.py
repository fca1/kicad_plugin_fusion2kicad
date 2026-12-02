"""Comparer lot API et SCRIPT sur copies : aucune installation ni sauvegarde."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import time
import uuid
import adsk.core
import adsk.electron

ROOT = Path(__file__).resolve().parents[2]


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def run(_context: str):
    case, mode, outcome = _context.split('_')
    if case not in ('tiny', 'full') or mode not in ('api', 'scr') or outcome not in ('ok', 'error'):
        raise ValueError('Cas inconnu')
    source = ROOT/'.local'/('november_tiny_replace' if case == 'tiny' else 'november_validation')
    folder = ROOT/'.local/comparatif_20261202'/(_context+'_'+uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    shutil.copy2(source/'original.brd', folder/'source.brd')
    shutil.copy2(source/'resultat/retour_fusion.json', folder/'retour_fusion.json')
    shutil.copy2(source/'resultat/controle_november.ulp', folder/'controle_november.ulp')
    spec = importlib.util.spec_from_file_location('comparison_engine', ROOT/'fusion/PasserelleNovember/engine.py')
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    original_batch = engine.run_batch
    timings = []
    meta = dict(case=case, mode=mode, outcome=outcome, folder=str(folder),
                source_sha256=hashlib.sha256((folder/'source.brd').read_bytes()).hexdigest(),
                engine_sha256=hashlib.sha256((ROOT/'fusion/PasserelleNovember/engine.py').read_bytes()).hexdigest(),
                python=sys.version, stage='import')
    app = adsk.core.Application.get()
    meta['fusion'] = app.version
    previous = app.activeDocument
    # On ne ferme que le document retourné par cet import, jamais les documents utilisateur.
    doc = None
    started = time.monotonic()
    dump(folder/'measurement.json', meta)
    try:
        doc = app.importManager.importToNewDocument(app.importManager.createElectronicsImportOptions(str(folder/'source.brd')))
        if doc is None:
            raise RuntimeError('Copie non ouverte')
        board = adsk.electron.Board.cast(app.activeProduct)
        before = engine.routing_snapshot(board, adsk.electron.Units)
        identity = engine.identity_snapshot(board)
        dump(folder/'before.json', before)
        dump(folder/'identity_before.json', identity)
        def measured_batch(target, commands):
            is_guard = len(commands) == 1 and commands[0].startswith('RUN ')
            commands = list(commands)
            if not is_guard:
                if outcome == 'error':
                    # Erreur après une première piste, pas avant toute mutation.
                    # Garder la suite pour mesurer aussi l'arrêt au premier échec.
                    position = next(i for i,c in enumerate(commands) if c.startswith('LINE '))+1
                    commands.insert(position, 'NOVEMBER_INVALID_COMMAND;')
                dump(folder/'commands.json', commands)
                meta['commands_sha256'] = hashlib.sha256(('\n'.join(commands)+'\n').encode()).hexdigest()
                if mode == 'scr':
                    script = folder/'application.scr'
                    script.write_text('\n'.join(commands)+'\n', encoding='utf-8')
                    submitted = ['SCRIPT '+engine.quoted_path(script)+';']
                else:
                    submitted = commands
            else:
                submitted = commands
            meta['stage'] = 'guard' if is_guard else 'application'
            meta['stage_started_elapsed'] = time.monotonic()-started
            dump(folder/'measurement.json', meta)
            t = time.monotonic()
            result = original_batch(target, submitted)
            timings.append(dict(stage=meta['stage'], seconds=time.monotonic()-t,
                                submitted=len(submitted), expanded=len(commands)))
            dump(folder/('guard_result.json' if is_guard else 'batch_result.json'), result)
            return result
        engine.run_batch = measured_batch
        engine.run_script = lambda target, commands, folder: measured_batch(target, commands)
        result = engine.apply_return(board, folder/'retour_fusion.json', adsk.electron.Units)
        after = engine.routing_snapshot(board, adsk.electron.Units)
        identity_after = engine.identity_snapshot(board)
        dump(folder/'after.json', after)
        dump(folder/'identity_after.json', identity_after)
        dump(folder/'result.json', result)
        meta.update(stage='finished', timings=timings, elapsed_seconds=time.monotonic()-started,
                    success=result['success'], rolled_back=result['rolled_back'], verified=result['verified'],
                    verification_error=result.get('verification_error'),
                    copper_restored=(before == after), identity_preserved=(identity == identity_after),
                    before_counts={k:len(v) for k,v in before.items()}, after_counts={k:len(v) for k,v in after.items()})
        dump(folder/'measurement.json', meta)
        print(json.dumps(meta, ensure_ascii=False))
    finally:
        if doc is not None:
            doc.close(False)
        if previous:
            previous.activate()
        meta['copy_closed'] = doc is not None
        meta['source_intact'] = hashlib.sha256((folder/'source.brd').read_bytes()).hexdigest() == meta['source_sha256']
        dump(folder/'measurement.json', meta)
