"""Interface native : carte courante et projet capturés directement dans KiCad."""
from pathlib import Path
import traceback
import pcbnew
import wx
from .service import run, run_command, create_from_brd


class BridgeDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title='Passerelle Fusion ↔ KiCad', size=(850,720),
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
            'Créer un projet KiCad depuis le BRD Fusion',
            'Importer les règles Fusion dans une copie du projet',
            'Préparer le retour des pistes et vias vers Fusion'],majorDimension=1,style=wx.RA_SPECIFY_COLS)
        layout.Add(self.mode,0,wx.EXPAND|wx.ALL,10)
        if self.board and any(self.board.GetFootprints()): self.mode.SetSelection(1)
        layout.Add(wx.StaticText(panel,label='Dossier des résultats'),0,wx.LEFT,10)
        self.folder = wx.DirPickerCtrl(panel,path=str(Path(name).parent if name else Path.home()),style=wx.DIRP_USE_TEXTCTRL)
        layout.Add(self.folder,0,wx.EXPAND|wx.ALL,10)
        hint=wx.StaticText(panel,label='Créer un projet : sélectionner le BRD et le dossier de destination.\nLes autres modes utilisent la carte ouverte, avec ses modifications non enregistrées.\nVias traversants uniquement. Le DRC Fusion reste nécessaire après le retour.')
        layout.Add(hint,0,wx.ALL,10)
        self.result = wx.TextCtrl(panel,style=wx.TE_MULTILINE|wx.TE_READONLY)
        layout.Add(self.result,1,wx.EXPAND|wx.ALL,10)
        layout.Add(wx.StaticText(panel,label='Commande à coller dans Fusion — vérifie et applique le routage en une seule fois'),0,wx.LEFT,10)
        self.command = wx.TextCtrl(panel,style=wx.TE_READONLY)
        layout.Add(self.command,0,wx.EXPAND|wx.ALL,10)
        self.copy = wx.Button(panel,label='Copier la commande RUN');self.copy.Disable()
        layout.Add(self.copy,0,wx.LEFT|wx.BOTTOM,10)
        self.copy.Bind(wx.EVT_BUTTON,self.copy_command)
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
        self.command.Clear();self.copy.Disable()
        try:
            with wx.BusyCursor():
                if self.mode.GetSelection()==0:
                    self.target,message=create_from_brd(pcbnew,self.brd.GetPath(),self.folder.GetPath())
                else:
                    self.target,message=run(pcbnew,self.board,self.brd.GetPath(),self.folder.GetPath(),self.mode.GetSelection()==1)
            self.result.SetValue(message+'\n\n'+str(self.target));self.open.Enable()
            if self.mode.GetSelection()==2:
                self.command.SetValue(run_command(self.target));self.copy.Enable()
        except Exception as error:
            self.result.SetValue(str(error))
            # Le diagnostic technique reste disponible dans la console KiCad.
            print(traceback.format_exc())
        finally:
            self.go.Enable()

    def copy_command(self,event):
        # Ne remplacer le presse-papiers qu'à la demande explicite du bouton.
        if not self.command.GetValue(): return
        if not wx.TheClipboard.Open():
            wx.MessageBox('Presse-papiers occupé. Réessayer.', 'Copie impossible', parent=self)
            return
        try:
            copied=wx.TheClipboard.SetData(wx.TextDataObject(self.command.GetValue()))
            if copied: wx.TheClipboard.Flush()
        finally:
            wx.TheClipboard.Close()
        if not copied:
            wx.MessageBox('La commande n’a pas pu être copiée.', 'Copie impossible', parent=self)


class PasserelleFusion(pcbnew.ActionPlugin):
    def defaults(self):
        self.name='Passerelle Fusion ↔ KiCad'
        self.category='Échange de cartes'
        self.description='Import BRD Fusion, règles et retour du routage'
        self.show_toolbar_button=True
        self.icon_file_name=str(Path(__file__).with_name('icon.png'))

    def Run(self):
        parent=next((w for w in wx.GetTopLevelWindows() if 'pcb' in w.GetName().lower()),None)
        dialog=BridgeDialog(parent)
        try: dialog.ShowModal()
        finally: dialog.Destroy()
