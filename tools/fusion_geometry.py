"""Transformation des coordonnées locales des empreintes Fusion vers le PCB."""
import math
import re


def rotation(rot):
    if not re.fullmatch(r'S?M?R-?\d+(?:\.\d+)?', rot):
        raise ValueError('Rotation de composant non prise en charge : '+rot)
    angle = float(rot.split('R')[1])
    if not math.isfinite(angle):
        raise ValueError('Rotation non finie')
    return angle, 'M' in rot


def element_point(element, x, y):
    angle, mirrored = rotation(element.get('rot', 'R0'))
    angle = math.radians(angle)
    ex, ey = float(element.get('x')), float(element.get('y'))
    if not all(math.isfinite(v) for v in (ex, ey, x, y)):
        raise ValueError('Coordonnée d’empreinte non finie')
    # Le miroir porte sur le point déjà tourné. L'ordre inverse inverse les
    # deux extrémités d'un connecteur MR90/MR270 (cas J3, erreur de 23 mm).
    tx = x*math.cos(angle)-y*math.sin(angle)
    ty = x*math.sin(angle)+y*math.cos(angle)
    return [ex+(-tx if mirrored else tx), ey+ty]


def copper_angle(element, local_angle=0):
    angle, mirrored = rotation(element.get('rot', 'R0'))
    # Les formes cuivre prises en charge sont centrosymétriques : 180-angle
    # et -angle décrivent la même forme. Le miroir inverse l'angle TOTAL.
    angle += local_angle
    return -angle if mirrored else angle
