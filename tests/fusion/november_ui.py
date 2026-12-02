"""Ouvrir la vraie fenêtre R96 sur copie ; contrôler puis fermer cette seule copie."""
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import types
import adsk.core
import adsk.electron

KEY = '_november_ui_validation'
ROOT = Path(__file__).resolve().parents[2]


def run(context):
    app = adsk.core.Application.get()
    if context == 'start':
        if KEY in sys.modules or app.userInterface.commandDefinitions.itemById('epi.passerelle.november.import'):
            raise RuntimeError('Une instance du complément existe déjà')
        folder=ROOT/'.local/validation_ui_r96'
        folder.mkdir(exist_ok=True)
        source=ROOT/'.local/november_validation'
        for original,target in [('original.brd','source.brd'),('resultat/retour_fusion.json','retour_fusion.json'),
                                ('resultat/controle_november.ulp','controle_november.ulp')]:
            shutil.copy2(source/original,folder/target)
        package=ROOT/'.local/november-scr-d3de45a-package/PasserelleNovember'
        version=json.loads((package/'_version.json').read_text())
        assert version['revision']==96 and not version['dirty']
        state=types.ModuleType(KEY)
        state.previous=app.activeDocument
        state.doc=app.importManager.importToNewDocument(app.importManager.createElectronicsImportOptions(str(folder/'source.brd')))
        state.folder=folder
        spec=importlib.util.spec_from_file_location('PasserelleNovemberUiTest',package/'PasserelleNovember.py',submodule_search_locations=[str(package)])
        state.addin=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=state.addin
        spec.loader.exec_module(state.addin)
        state.before=state.addin.apply_return.__globals__['routing_snapshot'](adsk.electron.Board.cast(app.activeProduct),adsk.electron.Units)
        sys.modules[KEY]=state
        print(str(folder/'retour_fusion.json'))
        state.addin.run('')
    elif context == 'finish':
        state=sys.modules[KEY]
        board=adsk.electron.Board.cast(state.doc.products.itemByProductType('ElectronicsBoardProductType'))
        # La cible doit encore être active ; ne jamais relire une autre carte.
        if app.activeDocument != state.doc:
            raise RuntimeError('La copie de validation n’est plus active')
        board=adsk.electron.Board.cast(app.activeProduct)
        engine=state.addin.apply_return.__globals__
        after=engine['routing_snapshot'](board,adsk.electron.Units)
        data=json.loads((state.folder/'retour_fusion.json').read_text(encoding='utf-8'))
        engine['verify_routing'](data['report'],after,state.before,adsk.electron.Units)
        journal=json.loads((state.folder/'application_november.json').read_text(encoding='utf-8'))
        assert journal['result']['verified'] and journal['result']['execution_mode']=='scr'
        (state.folder/'after_ui.json').write_text(json.dumps(after,indent=2),encoding='utf-8')
        print(json.dumps(journal))
        state.addin.stop('')
        state.doc.close(False)
        if state.previous:
            state.previous.activate()
        del sys.modules[KEY]
    else:
        raise ValueError('Contexte inconnu')
