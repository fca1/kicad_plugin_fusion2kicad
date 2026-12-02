"""Essais du transport SCR intégré, sur copies et sans installation."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import time
import uuid
import adsk.core
import adsk.electron


def run(_context: str):
    case, outcome = _context.split('_')
    if case not in ('tiny','full') or outcome not in ('ok','error','refus'):
        raise ValueError('Cas inconnu')
    root = Path(__file__).resolve().parents[2]
    source = root/'.local'/('november_tiny_replace' if case=='tiny' else 'november_validation')
    folder = root/'.local/integration_scr_20261202'/(_context+'_'+uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    for src, dst in [('original.brd','source.brd'),('resultat/retour_fusion.json','retour_fusion.json'),
                     ('resultat/controle_november.ulp','controle_november.ulp')]:
        shutil.copy2(source/src, folder/dst)
    manifest = folder/'retour_fusion.json'
    if outcome=='refus':
        guard = folder/'controle_november.ulp'
        guard.write_text('output(argv[1], "wt") { printf("REFUS_TEST"); } exit(1);', encoding='ascii')
        data=json.loads(manifest.read_text(encoding='utf-8'))
        data['guard_sha256']=hashlib.sha256(guard.read_bytes()).hexdigest()
        manifest.write_text(json.dumps(data),encoding='utf-8')
    spec=importlib.util.spec_from_file_location('scr_integration_engine',root/'fusion/PasserelleNovember/engine.py')
    engine=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    if outcome=='error':
        native_script=engine.run_script
        def fail_script(board, commands, folder):
            commands=list(commands)
            pos=next(i for i,c in enumerate(commands) if c.startswith('LINE '))+1
            commands.insert(pos,'NOVEMBER_INVALID_COMMAND;')
            return native_script(board,commands,folder)
        engine.run_script=fail_script
    app=adsk.core.Application.get()
    previous=app.activeDocument
    doc=app.importManager.importToNewDocument(app.importManager.createElectronicsImportOptions(str(folder/'source.brd')))
    if doc is None:
        raise RuntimeError('Copie non ouverte')
    try:
        board=adsk.electron.Board.cast(app.activeProduct)
        before=engine.routing_snapshot(board,adsk.electron.Units)
        identity=engine.identity_snapshot(board)
        started=time.monotonic()
        if outcome=='refus':
            try:
                engine.apply_return(board,manifest,adsk.electron.Units)
            except ValueError as error:
                if 'REFUS_TEST' not in str(error):
                    raise
                result=dict(refused=True,error=str(error))
            else:
                raise AssertionError('Refus ULP ignoré')
        else:
            result=engine.apply_return(board,manifest,adsk.electron.Units)
        after=engine.routing_snapshot(board,adsk.electron.Units)
        result.update(total_seconds=time.monotonic()-started,
                      identity_preserved=identity==engine.identity_snapshot(board),
                      copper_restored=before==after, folder=str(folder))
        for name,value in [('before',before),('after',after),('result',result)]:
            (folder/(name+'.json')).write_text(json.dumps(value,indent=2),encoding='utf-8')
        assert result['identity_preserved']
        if outcome=='ok':
            assert result['success'] and result['verified'] and result['execution_mode']=='scr'
        elif outcome=='error':
            assert not result['success'] and result['rolled_back'] and result['rollback_verified'] and result['copper_restored']
        else:
            assert result['copper_restored']
        print(json.dumps({k:v for k,v in result.items() if k!='results'}))
    finally:
        doc.close(False)
        if previous:
            previous.activate()
