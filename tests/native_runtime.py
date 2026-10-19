"""Oracle KiCad 10 réservé aux tests historiques ; jamais assemblé dans le plugin."""
from pathlib import Path
import pcbnew

class NativeRuntime:
    cli = Path(pcbnew.__file__).resolve().parents[2]/'kicad-cli.exe'
    version = pcbnew.GetBuildVersion()

    @staticmethod
    def get_board():
        return pcbnew.GetBoard()

    @staticmethod
    def board_path(board):
        return Path(board.GetFileName()).resolve() if board and board.GetFileName() else None

    @staticmethod
    def footprints(board):
        return board.GetFootprints()

    @staticmethod
    def snapshot(board, destination, include_project=False):
        pcbnew.PCB_IO_MGR.Save(pcbnew.PCB_IO_MGR.KICAD_SEXP, str(destination), board)
        if include_project:
            pcbnew.GetSettingsManager().SaveProjectCopy(str(destination.with_suffix('.kicad_pro')), board.GetProject())
