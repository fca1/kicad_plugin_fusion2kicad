"""Récepteur du retour direct KiCad, actif pendant la session Fusion."""
_receiver = None


def run(context):
    global _receiver
    if _receiver is None:
        from .receiver import Receiver
        _receiver = Receiver()


def stop(context):
    global _receiver
    if _receiver is not None:
        _receiver.stop()
        _receiver = None
