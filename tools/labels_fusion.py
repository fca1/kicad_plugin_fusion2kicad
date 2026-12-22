"""Géométrie des champs KiCad, exprimée dans le repère absolu du BRD."""
import math


def label_plan(current, baseline, elements, packages):
    # Le même importeur constitue le témoin : ses valeurs par défaut et ses
    # conversions de police ne deviennent jamais des modifications utilisateur.
    try:
        from .kicad_routage_vers_fusion import field, nodes
    except ImportError:
        from kicad_routage_vers_fusion import field, nodes

    def geometry(fp, prop, element):
        rotation = field(fp, 'at')[2:]
        x, y, *angle = map(float, field(prop, 'at'))
        r = math.radians(float(rotation[0]) if rotation else 0)
        effects = field(prop, 'effects')
        size = list(map(float, field(field(effects, 'font'), 'size')))
        justify = field(effects, 'justify', [])
        horizontal = next((v for v in justify if v in ('left', 'right')), 'center')
        vertical = next((v for v in justify if v in ('top', 'bottom')), 'center')
        align = 'center' if horizontal == vertical == 'center' else f'{vertical}-{horizontal}'
        mirrored = 'mirror' in justify
        # La carte KiCad peut avoir été translatée après import. L'implantation
        # est contrôlée par le générateur ; partir de l'origine Fusion du boîtier.
        xy = [round(float(element.get('x'))+x*math.cos(r)+y*math.sin(r), 6),
              round(float(element.get('y'))+x*math.sin(r)-y*math.cos(r), 6)]
        return xy, size, (-(angle or [0])[0] if mirrored else (angle or [0])[0]) % 360, align, mirrored

    def fields(fp):
        return {p[1]:p for p in nodes(fp, 'property') if p[1] in ('Reference','Value')}

    reference = {p[2]:fp for fp in nodes(baseline, 'footprint')
                 for p in nodes(fp, 'property') if p[1]=='Reference'}
    changes = []
    for ref, fp in current.items():
        element = elements[ref]
        old = reference[ref]
        for key, prop in fields(fp).items():
            original_prop = fields(old)[key]
            before = geometry(old, original_prop, element)
            xy, size, angle, align, mirror = geometry(fp, prop, element)
            unlocked = field(prop, 'unlocked', ['no']) == ['yes']
            original_unlocked = field(original_prop, 'unlocked', ['no']) == ['yes']
            if (xy, size, angle, align, mirror) == before and unlocked == original_unlocked:
                continue
            name = {'Reference':'NAME', 'Value':'VALUE'}[key]
            attr = element.find(f"attribute[@name='{name}']")
            detached = element.get('smashed') == 'yes'
            if attr is None and not detached:
                pkg = packages[(element.get('library'), element.get('package'))]
                attr = next((t for t in pkg.findall('text') if (t.text or '').upper()=='>'+name), None)
            if attr is None or 'size' not in attr.attrib:
                raise ValueError(f'{ref}>{name} : texte Fusion absent pour ce champ KiCad modifié')
            if len(size)!=2 or size[0]!=size[1]:
                raise ValueError(f'{ref}>{name} : Fusion exige une taille de texte uniforme')
            # KiCad retranche la largeur de trait lors de l’import du texte.
            height = float(attr.get('size')) + size[1] - before[1][1]
            if not all(math.isfinite(v) for v in (*xy, angle, height)) or not 0 < height <= 200:
                raise ValueError(f'{ref}>{name} : géométrie de texte non représentable')
            changes.append(dict(ref=ref, name=name, xy=xy, size=round(height,6),
                                angle=angle, align=align, mirror=mirror,
                                spin=(unlocked if angle != before[2] or unlocked != original_unlocked else 'S' in attr.get('rot','')),
                                detach=not detached))
    return changes

# L’alignement est ordonné comme adsk.electron.TextAlignments.
ALIGNMENTS = ('bottom-left','bottom-center','bottom-right','center-left','center','center-right','top-left','top-center','top-right')


def label_commands(labels, stage):
    """Sélectionner SIZE et ALIGN sur un point isolé contrôlé par le RUN."""
    import re
    if not labels:
        return []
    def number(v):
        if not isinstance(v, (int,float)) or not math.isfinite(v):
            raise ValueError('Coordonnée de texte invalide')
        return f'{v:.6f}'.rstrip('0').rstrip('.') or '0'
    tmp = f'({number(stage)} {number(stage)})'
    lines = ['DISPLAY ALL;']
    detached = set()
    for row in labels:
        ref, name = row['ref'], row['name']
        if not ref or re.search(r"[';>\\\x00-\x1f*?\[\]@]",ref) or name not in ('NAME','VALUE'):
            raise ValueError('Identifiant de texte non représentable en SCR')
        if row['align'] not in ALIGNMENTS or not 0 < row['size'] <= 200:
            raise ValueError('Style de texte non représentable')
        target = f"'{ref}>{name}'"
        if row['detach'] and ref not in detached:
            lines.append(f"REPOSITION '{ref}';")
            detached.add(ref)
        orientation = ('S' if row['spin'] else '')+('M' if row['mirror'] else '')+'R'+number(row['angle'])
        x, y = map(number,row['xy'])
        lines.extend([f'MOVE {target} {tmp};', f"CHANGE SIZE {number(row['size'])} {tmp};",
                      f"CHANGE ALIGN {row['align'].upper()} {tmp};", f'ROTATE ={orientation} {target};',
                      f'MOVE {target} ({x} {y});'])
    return lines+['DISPLAY LAST;']


def move_commands(moves):
    """Reconstruire les seules commandes MOVE autorisées dans les deux plugins."""
    import re
    lines, seen = [], set()
    for move in moves:
        ref = move['ref']
        if not ref or ref in seen or re.search(r"[';>\\\x00-\x1f*?\[\]@]", ref):
            raise ValueError('Référence de déplacement ambiguë')
        seen.add(ref)
        for xy in (move['origin'], move['target']):
            if len(xy) != 2 or not all(type(v) in (float,int) and math.isfinite(v) for v in xy):
                raise ValueError('Position de composant invalide')
        x, y = (f'{v:.6f}'.rstrip('0').rstrip('.') for v in move['target'])
        lines.append(f"MOVE '{ref}' ({x} {y});")
    return lines
