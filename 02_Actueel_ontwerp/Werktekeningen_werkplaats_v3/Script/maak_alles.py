# -*- coding: utf-8 -*-
"""Draait alles opnieuw: tekeningen metaal, DXF + controlebladen, en de gebundelde PDF's."""
import os, glob, subprocess, sys
from pypdf import PdfWriter
hier = os.path.dirname(os.path.abspath(__file__)); uit = os.path.abspath(os.path.join(hier, '..'))
for s in ('teken_metaal.py', 'maak_laser_dxf.py'):
    subprocess.check_call([sys.executable, os.path.join(hier, s)])
def bundel(bestanden, doel):
    w = PdfWriter()
    for b in bestanden: w.append(b)
    w.write(doel); w.close(); print(doel, len(bestanden), 'bladen')
met = sorted(glob.glob(os.path.join(uit, 'Metaal', 'FF-ST-*.pdf')))
las = sorted(glob.glob(os.path.join(uit, 'Laser_MDF', 'FF-BP-*.pdf')))
bundel(met, os.path.join(uit, 'Metaal', 'Werktekeningen_metaal.pdf'))
bundel(las, os.path.join(uit, 'Laser_MDF', 'Controlebladen_basisplaat.pdf'))
bundel(met + las, os.path.join(uit, 'Werktekeningen_metaal_en_basisplaat.pdf'))
