"""Réception locale ; toutes les opérations CAO restent sur le thread Fusion."""
from pathlib import Path
import json
import secrets
import threading
import time
import uuid
import adsk.core
import adsk.electron
from . import direct_link as link
from .engine import apply_return

EVENT = 'epi_november_direct_return'


class Receiver:
    def __init__(self):
        self.app = adsk.core.Application.get()
        self.stop_event = threading.Event()
        self.busy = False
        self.session = dict(protocol=1, id=uuid.uuid4().hex, token=secrets.token_hex(32))
        self.folder = link.root_path()/self.session['id']
        self.folder.mkdir(parents=True)
        self.event = self.app.registerCustomEvent(EVENT)
        self.handler = Handler(self)
        self.event.add(self.handler)
        self.thread = threading.Thread(target=self.poll, daemon=True)
        self.thread.start()

    def poll(self):
        while not self.stop_event.is_set():
            link.write_json(self.folder/'session.json', dict(self.session, heartbeat=time.time()))
            # fireCustomEvent est le seul appel Fusion autorisé depuis ce thread.
            if any(self.folder.glob('*.request')):
                self.app.fireCustomEvent(EVENT)
            self.stop_event.wait(.5)

    def stop(self):
        self.stop_event.set()
        self.thread.join(timeout=2)
        link.write_json(self.folder/'session.json', dict(self.session, heartbeat=0))
        self.event.remove(self.handler)
        self.app.unregisterCustomEvent(EVENT)

    def handle(self, request):
        if request.get('session') != self.session['id'] or not secrets.compare_digest(str(request.get('token','')), self.session['token']):
            raise ValueError('Session Fusion périmée ou requête non authentifiée.')
        if time.time()>request['deadline']:
            raise ValueError('Demande expirée ; aucune application effectuée.')
        if self.busy:
            raise ValueError('Un retour est déjà en cours dans Fusion.')
        self.busy = True
        try:
            manifest = Path(request['manifest']).resolve()
            if manifest.name != 'retour_fusion.json' or link.digest(manifest)!=request['sha256']:
                raise ValueError('Le retour préparé a changé.')
            if link.claim_path(manifest).exists():
                raise ValueError('Retour déjà pris en charge ; double envoi refusé.')
            app = self.app
            doc = app.activeDocument
            board = adsk.electron.Board.cast(app.activeProduct)
            if board is None or not hasattr(board, 'executeCommands'):
                raise ValueError('Activer le PCB cible dans Fusion, pas le schéma ou la vue 3D.')
            # Ne pas interrompre une commande utilisateur pour appliquer du cuivre.
            # Electron::Group est le mode de sélection au repos observé en 2707.1.23.
            if app.userInterface.activeCommand not in ('', 'SelectCommand', 'Electron::Group'):
                raise ValueError('Terminer la commande active dans Fusion avant le retour.')
            moves = json.loads(manifest.read_text(encoding='utf-8')).get('report', {}).get('moves', [])
            notice = f'{len(moves)} composant(s) seront déplacés.\n' if moves else ''
            answer = app.userInterface.messageBox(
                'Appliquer le retour KiCad à « '+doc.name+' » ?\n'
                + notice + 'Le routage des nets concernés sera remplacé.\n\n'+str(manifest),
                'Retour direct KiCad — confirmer le PCB cible',
                adsk.core.MessageBoxButtonTypes.YesNoButtonType)
            if answer != adsk.core.DialogResults.DialogYes:
                return dict(ok=False, cancelled=True, message='Retour annulé avant application ; PCB inchangé.')
            # Le dialogue peut pomper les événements : recontrôler cible et données
            # après confirmation, puis ne plus appeler doEvents avant le moteur.
            if app.activeDocument != doc or adsk.electron.Board.cast(app.activeProduct) != board:
                raise ValueError('Le PCB actif a changé depuis la confirmation.')
            if time.time()>request['deadline'] or link.digest(manifest)!=request['sha256']:
                raise ValueError('Demande expirée ou retour modifié pendant la confirmation.')
            link.claim(manifest, request['id'])
            result = apply_return(board, manifest, adsk.electron.Units)
            ok = result['success'] and result['verified']
            message = ('Routage appliqué et relu dans '+doc.name+'. Contrôler le DRC Fusion ; document non sauvegardé.' if ok else
                       'Import annulé ; cuivre et contacts initiaux restaurés et vérifiés.' if result['rollback_verified'] else
                       'Résultat non validé : contrôler Fusion et application_november.json.')
            return dict(ok=ok, message=message, result=result, target=doc.name)
        finally:
            self.busy = False


class Handler(adsk.core.CustomEventHandler):
    def __init__(self, receiver):
        super().__init__()
        self.receiver = receiver

    def notify(self, args):
        r = self.receiver
        for path in sorted(r.folder.glob('*.request')):
            # Prise en charge avant toute fenêtre modale, donc aucun événement
            # réentrant ne peut relire le même fichier.
            try:
                path.rename(path.with_suffix('.consumed'))
            except FileNotFoundError:
                continue  # Un événement réentrant a déjà consommé cette demande.
            try:
                request = json.loads(path.with_suffix('.consumed').read_text(encoding='utf-8'))
                if request['id'] != path.stem:
                    raise ValueError('Identifiant de demande incohérent.')
                result = r.handle(request)
            except Exception as error:
                result = dict(ok=False, message='Retour interrompu : '+str(error)+
                              ' Consulter application_november.json ; aucune relance automatique.')
            link.write_json(path.with_suffix('.response'), result)
