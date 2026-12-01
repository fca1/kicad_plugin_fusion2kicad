"""Sonde native sur une copie importée, sans toucher aux documents utilisateur."""
from pathlib import Path
import json
import adsk.core
import adsk.electron


def run(_context: str):
    root = Path(__file__).resolve().parents[2]
    app = adsk.core.Application.get()
    previous = app.activeDocument
    manager = app.importManager
    doc = manager.importToNewDocument(manager.createElectronicsImportOptions(
        str(root/'inputs/cube_pcb1/original.brd')))
    if doc is None:
        raise RuntimeError('Import de la copie impossible')
    try:
        board = adsk.electron.Board.cast(app.activeProduct)
        if board is None:
            raise RuntimeError('La copie importée ne fournit pas de Board actif')
        batch = board.createCommandInput()
        batch.stopOnError = True
        batch.rollbackOnError = True
        batch.addRange(['GRID MM;', 'LAYER 21;', 'LINE 0.1 (0 0) (1 0);',
                        'NOVEMBER_INVALID_COMMAND;', 'LINE 0.1 (1 0) (2 0);'])
        result = board.executeCommands(batch)
        report = dict(version=app.version, success=result.success, rolledBack=result.rolledBack,
                      started=result.startedCommandCount,
                      messages=[result.messages.item(i).text for i in range(result.messages.count)])
        print(json.dumps(report))
        if result.success or not result.rolledBack:
            raise RuntimeError('Annulation du lot non démontrée')
    finally:
        # Seule la copie créée par cette sonde est abandonnée.
        doc.close(False)
        if previous:
            previous.activate()
