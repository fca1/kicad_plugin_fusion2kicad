"""Commande Fusion locale : choisir un retour préparé puis l'appliquer au PCB actif."""
from pathlib import Path
import traceback
import adsk.core
import adsk.electron
from .engine import apply_return

# Fusion refuse les points dans cet identifiant (constaté en 2707.1.23).
ID = 'epi_passerelle_november_import'
handlers = []


class Execute(adsk.core.CommandEventHandler):
    def notify(self, args):
        app = adsk.core.Application.get()
        ui = app.userInterface
        try:
            board = adsk.electron.Board.cast(app.activeProduct)
            if board is None or not hasattr(board, 'executeCommands'):
                raise ValueError('Ouvrir un PCB dans Fusion novembre 2707.1.23 ou ultérieur.')
            picker = ui.createFileDialog()
            picker.title = 'Choisir le retour préparé dans KiCad'
            picker.filter = 'Retour Fusion (*.json)'
            if picker.showOpen() != adsk.core.DialogResults.DialogOK:
                return
            path = Path(picker.filename)
            # L'application doit rester un choix visible sur le PCB explicitement nommé.
            answer = ui.messageBox('Appliquer le retour KiCad à '+app.activeDocument.name+' ?\n'
                                   'Le routage des nets concernés sera remplacé.', 'Retour KiCad',
                                   adsk.core.MessageBoxButtonTypes.YesNoButtonType)
            if answer != adsk.core.DialogResults.DialogYes:
                return
            result = apply_return(board, path, adsk.electron.Units)
            if result['success'] and result['verified']:
                ui.messageBox('Routage appliqué et relu. Contrôler le DRC Fusion.\nLe document reste non sauvegardé.')
            elif result['rolled_back'] and result['rollback_verified']:
                ui.messageBox('Import annulé par Fusion ; cuivre et contacts initiaux vérifiés.\n'+str(result['messages']))
            else:
                ui.messageBox('Résultat à contrôler : '+str(result.get('verification_error', result['messages']))+
                              '\nNe pas considérer cet import comme validé. Voir application_november.json.')
        except Exception:
            ui.messageBox(traceback.format_exc(), 'Retour KiCad interrompu')


class Created(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        handler = Execute()
        args.command.execute.add(handler)
        handlers.append(handler)


def run(context):
    ui = adsk.core.Application.get().userInterface
    definition = ui.commandDefinitions.itemById(ID)
    if definition is None:
        definition = ui.commandDefinitions.addButtonDefinition(ID, 'Importer retour KiCad (novembre)',
                                                               'Appliquer un retour préparé au PCB actif')
    handler = Created()
    definition.commandCreated.add(handler)
    handlers.append(handler)
    # Scripts et compléments permet de lancer le complément sans dépendre d'un ID
    # de panneau Electronics qui peut varier entre versions.
    definition.execute()


def stop(context):
    definition = adsk.core.Application.get().userInterface.commandDefinitions.itemById(ID)
    if definition:
        definition.deleteMe()
    handlers.clear()
