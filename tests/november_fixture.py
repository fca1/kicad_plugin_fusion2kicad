"""Carte minimale pour isoler l'exécution native : deux pads et un via."""
from pathlib import Path
import contextlib
import io
import subprocess
import sys
import xml.etree.ElementTree as ET
import pcbnew
from tools.kicad_routage_vers_fusion import main
from tools.verifier_script_routage import check


def prepare(folder, zone=False, replace=False):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    tree = ET.parse(root/'inputs/cube_pcb1/original.brd')
    board = tree.find('./drawing/board')
    for tag in ('elements', 'libraries', 'signals', 'plain'):
        node = board.find(tag)
        if node is not None:
            board.remove(node)
    plain = ET.SubElement(board, 'plain')
    corners = [(0, 0), (20, 0), (20, 20), (0, 20)]
    for a,b in zip(corners, corners[1:]+corners[:1]):
        ET.SubElement(plain, 'wire', x1=str(a[0]), y1=str(a[1]), x2=str(b[0]), y2=str(b[1]), width='0', layer='20')
    lib = ET.SubElement(ET.SubElement(board, 'libraries'), 'library', name='November')
    pkg = ET.SubElement(ET.SubElement(lib, 'packages'), 'package', name='DEUXPADS')
    for name,x in [('1', '0'), ('2', '10')]:
        ET.SubElement(pkg, 'pad', name=name, x=x, y='0', drill='0.8', diameter='1.5')
    ET.SubElement(ET.SubElement(board, 'elements'), 'element', name='J1', library='November',
                  package='DEUXPADS', value='TEST', x='5', y='10', rot='R0')
    sig = ET.SubElement(ET.SubElement(board, 'signals'), 'signal', name='N')
    for name in ('1', '2'):
        ET.SubElement(sig, 'contactref', element='J1', pad=name)
    if replace:
        polygon = ET.SubElement(sig, 'polygon', layer='16', width='0.1')
        for x,y in [(2,5),(18,5),(18,15),(2,15)]:
            ET.SubElement(polygon, 'vertex', x=str(x), y=str(y))
    source = folder/'original.brd'
    tree.write(source, encoding='utf-8', xml_declaration=True)
    target = folder/'route.kicad_pcb'
    subprocess.run([str(Path(sys.executable).with_name('kicad-cli.exe')), 'pcb', 'import',
                    '--format', 'eagle', '-o', str(target), str(source)], check=True, capture_output=True)
    pcb = pcbnew.LoadBoard(str(target))
    for imported_zone in list(pcb.Zones()):
        pcb.Remove(imported_zone)
    pads = sorted(next(iter(pcb.GetFootprints())).Pads(), key=lambda p:p.GetNumber())
    a,b = [p.GetPosition() for p in pads]
    mid = pcbnew.VECTOR2I((a.x+b.x)//2, a.y)
    for start,end,layer in [(a,mid,pcbnew.F_Cu),(mid,b,pcbnew.B_Cu)]:
        track = pcbnew.PCB_TRACK(pcb)
        track.SetStart(start); track.SetEnd(end); track.SetLayer(layer)
        track.SetWidth(pcbnew.FromMM(.4)); track.SetNetCode(pads[0].GetNetCode()); pcb.Add(track)
    via = pcbnew.PCB_VIA(pcb)
    via.SetPosition(mid); via.SetWidth(pcbnew.FromMM(.8)); via.SetDrill(pcbnew.FromMM(.4))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetNetCode(pads[0].GetNetCode()); pcb.Add(via)
    pcbnew.SaveBoard(str(target), pcb)
    if zone or replace:
        x1,y1 = pcbnew.ToMM(a)
        x2,y2 = pcbnew.ToMM(b)
        points = [(x1-2,y1-3),(x2+2,y1-3),(x2+2,y2+3),(x1-2,y2+3)]
        polygon = ' '.join(f'(xy {x} {y})' for x,y in points)
        text = target.read_text(encoding='utf-8')
        target.write_text(text.rstrip()[:-1]+f'''(zone (net "N") (layer "B.Cu")
 (connect_pads yes (clearance 0.2)) (min_thickness 0.1)
 (fill yes (thermal_gap 0.2) (thermal_bridge_width 0.2) (island_removal_mode 0))
 (polygon (pts {polygon})))\n)''', encoding='utf-8')
    with contextlib.redirect_stdout(io.StringIO()):
        main([str(target), str(source), '--output', str(folder/'resultat'), '--name', 'november'])
        check(folder/'resultat')
    return folder


if __name__ == '__main__':
    print(prepare(sys.argv[1], '--zone' in sys.argv, '--replace' in sys.argv))
