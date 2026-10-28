"""Accès IPC à l'éditeur et CLI de la même installation, sans Python embarqué."""
from pathlib import Path
import os
import subprocess


class Runtime:
    def __init__(self, cli=None, socket_path=None):
        self.client = None
        if cli is None:
            # Ne jamais deviner le socket : plusieurs éditeurs/versions peuvent
            # coexister. KiCad transmet celui de l'éditeur qui lance l'action.
            supplied_socket = socket_path is not None
            socket_path = socket_path or os.environ.get('KICAD_API_SOCKET')
            if not socket_path:
                raise ValueError('Lancer la passerelle depuis le bouton IPC de KiCad (API activée).')
            if os.name == 'nt' and not supplied_socket:
                from .windows_ipc import validate_endpoint
                self.editor_pid = validate_endpoint(socket_path)
            from kipy import KiCad
            self.client = KiCad(socket_path=socket_path, client_name='fusion2kicad', timeout_ms=10000)
            self.version = self.client.get_version().full_version
            cli = self.client.get_kicad_binary_path('kicad-cli')
        self.cli = Path(cli).resolve()
        if not self.cli.is_file():
            raise ValueError('kicad-cli introuvable : '+str(self.cli))
        if self.client is None:
            result = subprocess.run([str(self.cli), '--version'], capture_output=True,
                text=True, timeout=15, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if result.returncode:
                raise ValueError('Impossible de déterminer la version de KiCad.')
            self.version = result.stdout.strip()
        if self.version.split('.')[0] not in ('10', '11'):
            raise ValueError('Cette passerelle nécessite KiCad 10 ou 11.')

    def get_board(self):
        if self.client is None:
            raise ValueError('Cette opération nécessite une connexion IPC à l’éditeur.')
        from kipy.proto.common.types import DocumentType
        docs = self.client.get_open_documents(DocumentType.DOCTYPE_PCB)
        if not docs:
            return None
        if len(docs) != 1:
            raise ValueError('Plusieurs cartes sont exposées : cible IPC ambiguë.')
        board = self.client.get_board()
        if board.document != docs[0]:
            raise RuntimeError("La carte active a changé ; recommencer.")
        return board

    @staticmethod
    def footprints(board):
        return board.get_footprints()

    @staticmethod
    def board_path(board):
        if board is None or not board.document.board_filename:
            return None
        path = Path(board.document.board_filename)
        if not path.is_absolute():
            parent = Path(board.document.project.path)
            if not parent.is_absolute():
                raise ValueError('La carte IPC ne fournit pas de chemin absolu : enregistrer le projet.')
            path = parent / path
        return path.resolve()

    def snapshot(self, board, destination, include_project=False):
        identity = board.document.SerializeToString()
        # save_as est SaveCopyOfDocument : ni SaveDocument ni changement de nom.
        # Pas de relance automatique après timeout : la copie peut déjà exister.
        board.save_as(str(destination), overwrite=False, include_project=include_project)
        current = self.get_board()
        if current is None or current.document.SerializeToString() != identity:
            raise RuntimeError('La carte active a changé pendant la capture ; recommencer.')
        if not Path(destination).is_file():
            raise RuntimeError('KiCad n’a pas produit la copie demandée.')
