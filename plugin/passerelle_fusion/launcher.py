"""Point d'entrée du processus Python géré par KiCad IPC."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main():
    import wx
    from passerelle_fusion.runtime import Runtime
    from passerelle_fusion.action import BridgeDialog
    app = wx.App(False)
    try:
        runtime = Runtime()
        dialog = BridgeDialog(None, runtime)
        try:
            dialog.ShowModal()
        finally:
            dialog.Destroy()
    except Exception as error:
        wx.MessageBox(str(error), 'Passerelle Fusion ↔ KiCad', wx.OK | wx.ICON_ERROR)


if __name__ == '__main__':
    main()
