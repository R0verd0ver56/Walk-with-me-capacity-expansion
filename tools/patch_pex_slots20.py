#!/usr/bin/env python3
"""Patch WayfarerQuestScript.pex (0.3.1) for 20 party slots without the Papyrus compiler.

Only integer literals inside existing instructions are changed (same instruction count, so
jump offsets stay valid). Matches the source in WayfarerQuestScript.psc (20-slot alias layout:
follower = slot, marker = slot + 20, seat = slot + 40, gather = slot + 60).
Usage: patch_pex_slots20.py in.pex out.pex
"""
import struct, sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
import pexlib

# (function, instruction index, argument index, expected old value, new value)
PATCHES = [
    ('EnsureReleaseStorage', 2, 1, 10, 20), ('EnsureReleaseStorage', 4, 1, 10, 20),
    ('RequestTetherHandoff', 3, 2, 10, 20),
    ('SyncRequested', 22, 1, 10, 20), ('SyncRequested', 24, 1, 10, 20),
    ('SyncRequested', 29, 1, 10, 20), ('SyncRequested', 31, 1, 10, 20),
    ('SyncRequested', 33, 1, 10, 20), ('SyncRequested', 35, 1, 10, 20),
    ('SyncRequested', 41, 2, 10, 20),     # While slot < 20
    ('SyncRequested', 66, 2, 5, 20),      # markerID = slot + 20
    ('SyncRequested', 68, 2, 5, 1000),    # old "slot >= 5" re-mapping branch can never run
    ('SyncRequested', 103, 2, 30, 60),    # gather alias = slot + 60
    ('SyncRequested', 144, 2, 20, 40),    # seat alias = slot + 40
]

def main(src, dst):
    data = bytearray(open(src, 'rb').read())
    P = pexlib.parse(bytes(data)); S = P['strings']
    funcs = {S[f['name']]: f for f in P['funcs']}
    for fn, idx, arg, old, new in PATCHES:
        t, v, pos = funcs[fn]['ins'][idx][1][arg]
        if t != 3 or v != old:
            raise SystemExit('unexpected literal in %s ins %d: type %d value %r (wanted %d) - '
                             'wrong .pex version?' % (fn, idx, t, v, old))
        data[pos + 1:pos + 5] = struct.pack('>i', new)
    open(dst, 'wb').write(data)
    # verify by re-parsing
    P2 = pexlib.parse(bytes(data)); f2 = {S[f['name']]: f for f in P2['funcs']}
    for fn, idx, arg, old, new in PATCHES:
        assert f2[fn]['ins'][idx][1][arg][1] == new
    print('patched %d literals -> %s' % (len(PATCHES), dst))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
