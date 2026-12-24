"""Builds only the haze material again, after a change of HAZE in kit_lib.py: Tools/run_scripts.sh build_haze"""
from kit_lib import haze_material

haze_material('M_Haze')
RESULT = {'material': 'M_Haze'}
