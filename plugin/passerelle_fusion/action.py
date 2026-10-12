"""Interface native : carte courante et projet capturés directement dans KiCad."""
from pathlib import Path
import traceback
import pcbnew
import wx
from .service import run


class BridgeDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title='Passerelle Fusion ↔ KiCad', size=(760,620),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.target = None
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        self.board = pcbnew.GetBoard()
        name = self.board.GetFileName() if self.board else ''
        layout.Add(wx.StaticText(panel,label='Carte ouverte : '+(name or '(aucune)')),0,wx.ALL,10)
        layout.Add(wx.StaticText(panel,label='BRD Fusion source'),0,wx.LEFT|wx.TOP,10)
        self.brd = wx.FilePickerCtrl(panel,message='Choisir le BRD XML Fusion',wildcard='Carte Fusion (*.brd)|*.brd',style=wx.FLP_OPEN|wx.FLP_FILE_MUST_EXIST|wx.FLP_USE_TEXTCTRL)
        layout.Add(self.brd,0,wx.EXPAND|wx.ALL,10)
        self.mode = wx.RadioBox(panel,label='Opération',choices=[
            'Importer les règles Fusion dans une copie du projet',
            'Préparer le retour des pistes et vias vers Fusion'],majorDimension=1,style=wx.RA_SPECIFY_COLS)
        layout.Add(self.mode,0,wx.EXPAND|wx.ALL,10)
        layout.Add(wx.StaticText(panel,label='Dossier des résultats'),0,wx.LEFT,10)
        self.folder = wx.DirPickerCtrl(panel,path=str(Path(name).parent if name else Path.home()),style=wx.DIRP_USE_TEXTCTRL)
        layout.Add(self.folder,0,wx.EXPAND|wx.ALL,10)
        hint=wx.StaticText(panel,label='La copie inclut les modifications présentes dans l’éditeur.\nFermer les réglages de carte après les avoir validés avant de lancer la passerelle.\nVias traversants uniquement. Le DRC Fusion reste nécessaire après le retour.')
        layout.Add(hint,0,wx.ALL,10)
        self.result = wx.TextCtrl(panel,style=wx.TE_MULTILINE|wx.TE_READONLY)
        layout.Add(self.result,1,wx.EXPAND|wx.ALL,10)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.go=wx.Button(panel,label='Préparer')
        self.open=wx.Button(panel,label='Ouvrir le résultat');self.open.Disable()
        close=wx.Button(panel,wx.ID_CLOSE,label='Fermer')
        for button in (self.go,self.open,close): buttons.Add(button,0,wx.ALL,5)
        layout.Add(buttons,0,wx.ALIGN_RIGHT|wx.ALL,5)
        panel.SetSizer(layout)
        outer=wx.BoxSizer(wx.VERTICAL);outer.Add(panel,1,wx.EXPAND);self.SetSizer(outer)
        self.go.Bind(wx.EVT_BUTTON,self.prepare)
        self.open.Bind(wx.EVT_BUTTON,lambda event: wx.LaunchDefaultApplication(str(self.target)))
        close.Bind(wx.EVT_BUTTON,lambda event:self.EndModal(wx.ID_CLOSE))
        self.CentreOnParent()

    def prepare(self,event):
        self.go.Disable();self.open.Disable();self.target=None
        try:
            with wx.BusyCursor():
                self.target,message=run(pcbnew,self.board,self.brd.GetPath(),self.folder.GetPath(),self.mode.GetSelection()==0)
            self.result.SetValue(message+'\n\n'+str(self.target));self.open.Enable()
        except Exception as error:
            self.result.SetValue(str(error))
            # Le diagnostic technique reste disponible dans la console KiCad.
            print(traceback.format_exc())
        finally:
            self.go.Enable()


class PasserelleFusion(pcbnew.ActionPlugin):
    def defaults(self):
        self.name='Passerelle Fusion ↔ KiCad'
        self.category='Échange de cartes'
        self.description='Règles Fusion et retour pistes/vias depuis la carte ouverte'
        self.show_toolbar_button=True
        self.icon_file_name=str(Path(__file__).with_name('icon.png'))

    def Run(self):
        parent=next((w for w in wx.GetTopLevelWindows() if 'pcb' in w.GetName().lower()),None)
        dialog=BridgeDialog(parent)
        try: dialog.ShowModal()
        finally: dialog.Destroy()
