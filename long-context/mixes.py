# shared mix templates (tracks copy and tweak)
import copy
from kit import *  # noqa
BASE = {
    'kick': dict(group='kick', hp=28, eq=[(56, 1.5, 1.2), (280, -4, 1.0), (4000, 1.0, 0.8)]),
    'bass': dict(group='low', hp=30, duck=0.9, duck_rel=0.24, eq=[(120, 1.0, 1.0), (350, -3, 1.0)]),
    'rumble': dict(group='low', hp=30, lp=220),
    'clap': dict(group='drums', hp=220, verb=('plate', 0.25), shelf=[('hi', 7000, -2)], gain=-3),
    'snare': dict(group='drums', hp=150, verb=('plate', 0.2), gain=-3),
    'hats': dict(group='drums', hp=5500, shelf=[('hi', 11000, -3)], gain=-4),
    'ride': dict(group='drums', hp=3000, shelf=[('hi', 11000, -2)], gain=-6),
    'perc': dict(group='drums', hp=70, verb=('room', 0.25), comp=(-18, 2.5, 5, 80), gain=-2),
    'drums_fx': dict(group='fx', hp=180, verb=('plate', 0.25), gain=-3),
    'pad': dict(group='music', hp=160, duck=0.45, width=0.9, eq=[(400, -2, 0.9)], verb=('hall', 0.25), gain=-4),
    'arp': dict(group='music', hp=250, duck=0.35, delay=(0.75, 0.38, 0.3), verb=('plate', 0.18), gain=-5),
    'bell': dict(group='music', hp=300, verb=('hall', 0.45), delay=(0.75, 0.35, 0.25), gain=-2),
    'pluck': dict(group='music', hp=250, delay=(0.75, 0.35, 0.3), verb=('hall', 0.25), gain=-4),
    'stab': dict(group='music', hp=200, duck=0.3, delay=(0.75, 0.42, 0.35), verb=('plate', 0.25), gain=-4),
    'lead': dict(group='music', hp=180, duck=0.35, verb=('hall', 0.3), delay=(0.75, 0.3, 0.2), eq=[(350, -2.5, 1.0)], gain=-3),
    'lead2': dict(group='music', hp=220, duck=0.3, verb=('hall', 0.35), delay=(0.5, 0.3, 0.2), gain=-5),
    'acid': dict(group='music', hp=90, duck=0.45, delay=(0.75, 0.3, 0.18), verb=('plate', 0.1), eq=[(300, -2, 1.0)], gain=-4),
    'vox': dict(group='music', hp=200, verb=('hall', 0.45), delay=(0.75, 0.3, 0.2), width=0.4, gain=-1),
    'fx': dict(group='fx', hp=40, verb=('hall', 0.2), gain=-5),
}
def mix(**over):
    m = copy.deepcopy(BASE)
    for k, v in over.items():
        if k.startswith('_'): m[k] = v
        elif k in m and isinstance(v, dict): m[k].update(v)
        else: m[k] = v
    return m
