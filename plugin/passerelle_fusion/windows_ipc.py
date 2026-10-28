"""Identité du serveur Windows et contournement de collision KiCad 10.0.7."""
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import tempfile


def reserve_standard_socket(directory=None):
    # KiCad 10.0.7 teste l’existence d’un fichier pour choisir api-PID.sock.
    # Un pipe Windows n’est pas un fichier : ce témoin force le chemin par PID.
    # Ne jamais écraser un objet préexistant, ni toucher aux pipes actifs.
    path = Path(directory or tempfile.gettempdir())/'kicad'/'api.sock'
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open('x', encoding='utf-8') as stream:
            stream.write('Passerelle Fusion : réserver api.sock pour les canaux par PID.\n')
    except FileExistsError:
        pass
    return path


def pipe_owner(socket):
    if not socket.startswith('ipc://'):
        raise ValueError('Adresse IPC Windows non reconnue.')
    kernel = c.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
    kernel.CreateFileW.restype = w.HANDLE
    kernel.GetNamedPipeServerProcessId.argtypes = [w.HANDLE,c.POINTER(w.ULONG)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    handle = kernel.CreateFileW('\\\\.\\pipe\\'+socket[6:],0xc0000000,0,None,3,0,None)
    if handle == w.HANDLE(-1).value:
        raise OSError(c.get_last_error(), 'Canal IPC inaccessible.')
    try:
        owner = w.ULONG()
        if not kernel.GetNamedPipeServerProcessId(handle,c.byref(owner)):
            raise OSError(c.get_last_error(), 'Propriétaire IPC inaccessible.')
        return owner.value
    finally:
        kernel.CloseHandle(handle)


def process_table():
    class Entry(c.Structure):
        _fields_ = [('size',w.DWORD),('usage',w.DWORD),('pid',w.DWORD),
                    ('heap',c.c_size_t),('module',w.DWORD),('threads',w.DWORD),
                    ('parent',w.DWORD),('priority',w.LONG),('flags',w.DWORD),
                    ('exe',w.WCHAR*260)]
    kernel = c.WinDLL('kernel32',use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = [w.DWORD,w.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = w.HANDLE
    kernel.Process32FirstW.argtypes = [w.HANDLE,c.POINTER(Entry)]
    kernel.Process32NextW.argtypes = [w.HANDLE,c.POINTER(Entry)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    handle = kernel.CreateToolhelp32Snapshot(2,0)
    if handle == w.HANDLE(-1).value:
        raise OSError(c.get_last_error(), 'Liste des processus inaccessible.')
    try:
        entry = Entry();entry.size=c.sizeof(entry);result={}
        ok = kernel.Process32FirstW(handle,c.byref(entry))
        while ok:
            result[entry.pid]=(entry.parent,entry.exe.lower())
            ok=kernel.Process32NextW(handle,c.byref(entry))
        return result
    finally:
        kernel.CloseHandle(handle)


def launching_editor(table=None, pid=None):
    table = process_table() if table is None else table
    pid = os.getpid() if pid is None else pid
    seen=set()
    while pid in table and pid not in seen:
        seen.add(pid)
        parent,name=table[pid]
        if name in ('pcbnew.exe','kicad.exe'):
            return pid
        pid=parent
    raise ValueError('Relancez la passerelle depuis le bouton de cet éditeur KiCad.')


def validate_endpoint(socket):
    reserve_standard_socket()
    expected=launching_editor()
    if pipe_owner(socket) != expected:
        raise ValueError('Connexion d’une autre instance KiCad. Après sauvegarde, fermez et '
                         'rouvrez cet éditeur une fois pour activer les canaux séparés.')
    return expected
