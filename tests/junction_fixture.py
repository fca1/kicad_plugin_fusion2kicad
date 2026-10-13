"""Variante de test aux deux contacts +24V déjà raccordés dans la source.

L'archive historique contient du 0,418 mm sur BIG_POWER minimum 0,8 mm.
Le convertisseur conserve les pistes source mais ne doit plus créer ses
propres raccords sous ce minimum. Pour tester ZIP/zones/couches, on utilise
donc une variante explicitement connectée ; l'archive reste intacte et son
export avec avertissement fait l'objet d'un test séparé. Ce fixture n'est pas un PCB conforme DRC.
"""


def connected_fixture(text):
    links = '''
    (segment (start 80.1011 76.3336) (end 80.6 75.8) (width 0.418) (layer "F.Cu") (net "+24V") (uuid "0551a983-b70f-470b-b333-e443ed2c7721"))
    (segment (start 85.4911 75.831) (end 85.5 75.8) (width 0.418) (layer "F.Cu") (net "+24V") (uuid "0551a983-b70f-470b-b333-e443ed2c7722"))
'''
    return text.rstrip()[:-1] + links + ')\n'
