"""Mémoire RAM liée au processus éditeur, partagée entre lancements IPC Windows."""
import ctypes
from ctypes import wintypes
import hashlib
from multiprocessing.connection import Client, Listener
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

_helpers = []  # Garder les handles Python vivants ; leur durée dépend de l'éditeur.


def editor_handle(pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    handle = kernel.OpenProcess(0x100000 | 0x1000, False, pid)
    if not handle:
        raise OSError('Session éditeur inaccessible')
    values = [wintypes.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(handle, *[ctypes.byref(v) for v in values]):
        kernel.CloseHandle(handle)
        raise OSError('Date de création éditeur inaccessible')
    created = (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime
    return kernel, handle, created


class SessionMemory:
    def __init__(self, pid, token):
        kernel, handle, created = editor_handle(pid)
        kernel.CloseHandle(handle)
        if not token:
            raise ValueError('Jeton de session IPC absent')
        self.pid, self.created = pid, created
        self.key = hashlib.sha256((str(pid)+':'+str(created)+':'+token).encode()).digest()
        self.address = r'\\.\pipe\fusion-session-'+hashlib.sha256(self.key).hexdigest()[:32]

    def request(self, operation, value=None):
        with Client(self.address, family='AF_PIPE', authkey=self.key) as connection:
            connection.send((operation, value))
            if not connection.poll(3):
                raise TimeoutError('Mémoire de session indisponible')
            return connection.recv()

    def load(self):
        try:
            return self.request('get')
        except (FileNotFoundError, ConnectionRefusedError):
            pass
        # Le secret passe par stdin, jamais par les arguments ou un fichier.
        process = subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve()),
                                    str(self.pid), str(self.created), self.address],
                                   stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        process.stdin.write(self.key)
        process.stdin.close()
        _helpers.append(process)
        for _ in range(30):
            try:
                return self.request('get')
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(.05)
        raise TimeoutError('Démarrage de la mémoire de session impossible')

    def save(self, source, folder):
        self.request('set', (source, folder if source else ''))


def serve(pid, expected_created, address, key):
    kernel, handle, created = editor_handle(pid)
    if created != expected_created:
        kernel.CloseHandle(handle)
        return
    def end_with_editor():
        kernel.WaitForSingleObject(handle, 0xffffffff)
        kernel.CloseHandle(handle)
        # Fermer le pipe et effacer la RAM même si aucun client ne se reconnecte.
        os._exit(0)
    threading.Thread(target=end_with_editor, daemon=True).start()
    try:
        listener = Listener(address, family='AF_PIPE', authkey=key)
    except OSError:
        return  # Un autre lancement du même éditeur a gagné la création.
    value = ('', '')
    with listener:
        while True:
            try:
                with listener.accept() as connection:
                    if not connection.poll(3):
                        continue
                    operation, incoming = connection.recv()
                    if operation == 'set' and isinstance(incoming, tuple) and len(incoming) == 2 and all(isinstance(s, str) and len(s) < 32768 for s in incoming):
                        value = incoming
                    connection.send(value)
            except (EOFError, OSError):
                continue


if __name__ == '__main__':
    serve(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.stdin.buffer.read(32))
