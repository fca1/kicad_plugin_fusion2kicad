"""Export de contrôle local de la copie de test ; ne sauvegarde pas le document."""
import adsk.core
import adsk.electron
from pathlib import Path


def run(_context: str):
    doc = adsk.electron.BoardDocument.cast(adsk.core.Application.get().activeDocument)
    assert doc and doc.name.startswith('diagnostic_zone'), 'Activer uniquement la copie diagnostic_zone'
    destination = Path('C:/Users/frant/Documents/ChatGPT/script_krt_fusion/output/diagnostic_zone/retour_fusion.brd')
    assert not destination.exists(), 'Ne pas écraser un export existant'
    manager = doc.board.exportManager
    assert manager.execute(manager.createEagleBrdExportOptions(str(destination)))
    print(str(destination))
