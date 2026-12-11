#!/usr/bin/env python3
"""Python port of tools/build-esl.ps1 (writes Wayfarer.esp + SEQ/Wayfarer.seq).

  build_esl.py OUT.esp [--slots N] [--legacy]

--legacy reproduces the 0.3.1 10-slot layout (used to check this port byte-for-byte against
the shipped Wayfarer.esp). Default is the 20-slot layout:
  slots 0-9 keep their 0.3.1 form IDs, slots 10-19 use the +0x100 / 0x900 blocks;
  aliases: follower = slot, marker = 20 + slot, seat = 40 + slot, gather = 60 + slot.
"""
import struct, sys, os

OWN = 0x01000000
QUST = 0x01000805
SANDBOX = 0x0100080B
TRAVEL_TEMPLATE = 0x00016FAA
QUEST_PRIORITY = 0x60
FORM_VERSION = 44

def u32(v): return struct.pack('<I', v & 0xFFFFFFFF)
def u16(v): return struct.pack('<H', v)
def f32(v): return struct.pack('<f', v)
def z(s): return s.encode('ascii') + b'\0'
def sub(sig, data=b''): return sig.encode('ascii') + u16(len(data)) + data
def record(sig, form, flags, data):
    return sig.encode('ascii') + u32(len(data)) + u32(flags) + u32(form) + u32(0) + u16(FORM_VERSION) + u16(0) + data
def group(label, payload):
    return b'GRUP' + u32(len(payload) + 24) + label.encode('ascii') + u32(0) + u32(0) + u32(0) + payload

class Layout:
    def __init__(self, slots, legacy):
        self.slots, self.legacy = slots, legacy
    def loc(self, base, slot):
        if self.legacy or slot < 10: return base + slot
        return base + 0x100 + (slot - 10)
    def full(self, local): return OWN + local
    def package_id(self, slot):
        if slot < 5: return OWN + 0x800 + slot
        if slot < 10: return OWN + 0x800 + slot + 1
        return self.full(0x900 + slot - 10)
    def follower_alias(self, slot):
        if self.legacy: return slot if slot < 5 else slot + 5
        return slot
    def marker_alias(self, slot):
        if self.legacy: return slot + 5 if slot < 5 else slot + 10
        return 20 + slot
    def seat_alias(self, slot): return 20 + slot if self.legacy else 40 + slot
    def gather_alias(self, slot): return 30 + slot if self.legacy else 60 + slot

def condition(value, gate):
    return u32(0) + f32(value) + u32(74) + u32(gate) + u32(0) + u32(0) + u32(0) + u32(0xFFFFFFFF)

TAIL_BLOCKS = b''.join(sub(b, b'') + sub('INAM', bytes(4)) + sub('PDTO', bytes(8)) for b in ('POBA', 'POEA', 'POCA'))

def make_package(L, slot):
    d = sub('EDID', z('WayfarerFollowPackage%d' % slot))
    d += sub('PKDT', bytes([0x00,0x20,0x00,0x00, 0x12,0x00,0x00,0xFF, 0x80,0x00,0x00,0x00]))
    d += sub('PSDT', bytes([0xFF,0xFF,0x00,0xFF, 0xFF,0x00,0x00,0x00, 0x00,0x00,0x00,0x00]))
    d += sub('QNAM', u32(QUST))
    d += sub('PKCU', u32(3) + u32(TRAVEL_TEMPLATE) + u32(3))
    d += sub('ANAM', z('Location'))
    d += sub('PLDT', u32(8) + u32(L.marker_alias(slot)) + u32(65))
    d += sub('ANAM', z('Bool')) + sub('CNAM', b'\0')
    d += sub('ANAM', z('Bool')) + sub('CNAM', b'\0')
    for u in (0x00, 0x02, 0x04): d += sub('UNAM', bytes([u]))
    d += sub('XNAM', bytes([0x05]))
    d += TAIL_BLOCKS
    return record('PACK', L.package_id(slot), 0, d)

def make_gather(L, slot):
    d = sub('EDID', z('WayfarerGatherPackage%d' % slot))
    d += sub('PKDT', bytes([0x00,0x20,0x00,0x00, 0x12,0x00,0x00,0xFF, 0x80,0x00,0x00,0x00]))
    d += sub('PSDT', bytes([0xFF,0xFF,0x00,0xFF, 0xFF,0x00,0x00,0x00, 0x00,0x00,0x00,0x00]))
    d += sub('CTDA', condition(2.0, L.full(L.loc(0x830, slot))))
    d += sub('QNAM', u32(QUST))
    d += sub('PKCU', u32(3) + u32(TRAVEL_TEMPLATE) + u32(3))
    d += sub('ANAM', z('Location'))
    d += sub('PLDT', u32(8) + u32(L.gather_alias(slot)) + u32(45))
    d += sub('ANAM', z('Bool')) + sub('CNAM', b'\0')
    d += sub('ANAM', z('Bool')) + sub('CNAM', b'\0')
    for u in (0x00, 0x02, 0x04): d += sub('UNAM', bytes([u]))
    d += sub('XNAM', bytes([0x05]))
    d += TAIL_BLOCKS
    return record('PACK', L.full(L.loc(0x870, slot)), 0, d)

def make_sandbox(L, slot, social=False, pose=False):
    name = 'WayfarerPosePackage%d' if pose else 'WayfarerSocialPackage%d' if social else 'WayfarerSandboxPackage%d'
    d = sub('EDID', z(name % slot))
    d += sub('PKDT', bytes([0x00,0x20,0x00,0x00,0x12,0x00,0x00,0xFF,0,0,0,0]))
    d += sub('PSDT', bytes([0xFF,0xFF,0,0xFF,0xFF,0,0,0,0,0,0,0]))
    gate = L.full(L.loc(0x860, slot)) if pose else L.full(L.loc(0x830, slot)) if social else SANDBOX
    d += sub('CTDA', condition(1.0, gate))
    d += sub('QNAM', u32(QUST))
    d += sub('PKCU', u32(12) + u32(0x1C254) + u32(10))
    d += sub('ANAM', z('Location'))
    if social or pose: loc = u32(2) + u32(0) + u32(80)
    else: loc = u32(8) + u32(L.marker_alias(slot)) + u32(200)
    d += sub('PLDT', loc)
    beh = (0,)*10 if pose else (0,0,0,1,0,0,0,0,0,0) if social else (0,1,0,1,1,1,1,1,0,0)
    for v in beh: d += sub('ANAM', z('Bool')) + sub('CNAM', bytes([v]))
    d += sub('ANAM', z('Float')) + sub('CNAM', f32(50))
    for uid in (0,14,1,3,4,5,6,31,7,25,27,29): d += sub('UNAM', bytes([uid]))
    d += sub('XNAM', bytes([32]))
    d += TAIL_BLOCKS
    base = 0x840 if pose else 0x820 if social else 0x810
    return record('PACK', L.full(L.loc(base, slot)), 0, d)

def make_seat(L, slot):
    d = sub('EDID', z('WayfarerSeatPackage%d' % slot))
    d += sub('PKDT', bytes([0x00,0x20,0,0,0x12,0x00,0,0xFF,0,0,0,0]))
    d += sub('PSDT', bytes([0xFF,0xFF,0,0xFF,0xFF,0,0,0,0,0,0,0]))
    d += sub('CTDA', condition(2.0, L.full(L.loc(0x860, slot))))
    d += sub('QNAM', u32(QUST))
    d += sub('PKCU', u32(3) + u32(0xA9277) + u32(2))
    d += sub('ANAM', z('SingleRef')) + sub('PTDA', u32(4) + u32(L.seat_alias(slot)) + u32(0))
    d += sub('ANAM', z('Float')) + sub('CNAM', f32(120))
    d += sub('ANAM', z('Bool')) + sub('CNAM', bytes([0]))
    for uid in (16, 3, 4): d += sub('UNAM', bytes([uid]))
    d += sub('XNAM', bytes([17]))
    d += TAIL_BLOCKS
    return record('PACK', L.full(L.loc(0x850, slot)), 0, d)

def make_glob(edid, form):
    return record('GLOB', form, 0, sub('EDID', z(edid)) + sub('FNAM', bytes([0x66])) + sub('FLTV', f32(0)))

def alias_block(L, index, name, slot, with_packages):
    d = sub('ALST', u32(index)) + sub('ALID', z(name)) + sub('FNAM', u32(0x202))
    if with_packages:
        for base in (0x850, 0x840, 0x870, 0x820, 0x810):
            d += sub('ALPC', u32(L.full(L.loc(base, slot))))
        d += sub('ALPC', u32(L.package_id(slot)))
    d += sub('VTCK', u32(0)) + sub('ALED')
    return d

def vmad(script):
    name = script.encode('ascii')
    return u16(5) + u16(2) + u16(1) + u16(len(name)) + name + b'\0' + u16(0)

def make_quest(L):
    n = L.slots
    d = sub('EDID', z('WayfarerQuest')) + sub('VMAD', vmad('WayfarerQuestScript')) + sub('FULL', z('Walk With Me'))
    d += sub('DNAM', u16(0x0019) + bytes([QUEST_PRIORITY, 0xFF]) + u32(0) + u32(0))
    d += sub('NEXT') + sub('ANAM', u32(n * 4))
    if L.legacy:
        for i in range(5): d += alias_block(L, L.follower_alias(i), 'WayfarerFollower%d' % i, i, True)
        for i in range(5): d += alias_block(L, L.marker_alias(i), 'WayfarerMarker%d' % i, i, False)
        for i in range(5, n): d += alias_block(L, L.follower_alias(i), 'WayfarerFollower%d' % i, i, True)
        for i in range(5, n): d += alias_block(L, L.marker_alias(i), 'WayfarerMarker%d' % i, i, False)
    else:
        for i in range(n): d += alias_block(L, L.follower_alias(i), 'WayfarerFollower%d' % i, i, True)
        for i in range(n): d += alias_block(L, L.marker_alias(i), 'WayfarerMarker%d' % i, i, False)
    for i in range(n): d += alias_block(L, L.seat_alias(i), 'WayfarerGroundSeat%d' % i, i, False)
    for i in range(n): d += alias_block(L, L.gather_alias(i), 'WayfarerGatherMarker%d' % i, i, False)
    return record('QUST', QUST, 0, d)

def make_header(count):
    hedr = f32(1.7) + u32(count) + u32(0x887)
    d = sub('HEDR', hedr) + sub('CNAM', z('Tobih')) + sub('SNAM', z('Walk With Me - travelling companions and contextual rest'))
    d += sub('MAST', z('Skyrim.esm')) + sub('DATA', bytes(8))
    return record('TES4', 0, 0x200, d)

def wstr(s):
    b = s.encode('ascii'); return u16(len(b)) + b

def dialogue_vmad(script):
    return vmad(script) + bytes([2, 1]) + wstr(script) + b'\x01' + wstr(script) + wstr('Fragment_0')

def build(slots, legacy):
    L = Layout(slots, legacy)
    packs = b''
    for i in range(slots): packs += make_package(L, i)
    for i in range(slots): packs += make_sandbox(L, i)
    for i in range(slots): packs += make_sandbox(L, i, True)
    for i in range(slots): packs += make_sandbox(L, i, False, True)
    for i in range(slots): packs += make_seat(L, i)
    for i in range(slots): packs += make_gather(L, i)
    f = make_header(slots * 8 + 9) + group('PACK', packs) + group('QUST', make_quest(L))
    g = make_glob('WayfarerSandboxActive', SANDBOX)
    for i in range(slots): g += make_glob('WayfarerSocialActive%d' % i, L.full(L.loc(0x830, i)))
    for i in range(slots): g += make_glob('WayfarerPoseActive%d' % i, L.full(L.loc(0x860, i)))
    f += group('GLOB', g)
    f += group('FACT', record('FACT', 0x01000880, 0, sub('EDID', z('WayfarerDialogueState')) + sub('DATA', u32(1))))
    branches = b''; topics = b''
    for action in range(2):
        branch, topic, info = 0x01000881 + action, 0x01000883 + action, 0x01000885 + action
        verb = 'Add' if action == 0 else 'Remove'
        prompt = '[Walk With Me] Walk with me.' if action == 0 else '[Walk With Me] Follow your own lead.'
        b = sub('EDID', z('WayfarerDialogue%sBranch' % verb)) + sub('QNAM', u32(QUST)) + sub('TNAM', u32(0)) + sub('DNAM', u32(1)) + sub('SNAM', u32(topic))
        branches += record('DLBR', branch, 0, b)
        t = sub('EDID', z('WayfarerDialogue%sTopic' % verb)) + sub('FULL', z(prompt)) + sub('PNAM', f32(50)) + sub('BNAM', u32(branch))
        t += sub('QNAM', u32(QUST)) + sub('DATA', bytes(4)) + sub('SNAM', b'CUST') + sub('TIFC', u32(1))
        topics += record('DIAL', topic, 0, t)
        rank = 0 if action == 0 else 2
        cond = u32(0) + f32(rank) + u32(73) + u32(0x01000880) + u32(0) + u32(0) + u32(0) + u32(0xFFFFFFFF)
        i = sub('VMAD', dialogue_vmad('WayfarerDialogue%s' % verb)) + sub('ENAM', bytes([1,0,0,0])) + sub('TPIC', u32(topic))
        i += sub('PNAM', u32(0)) + sub('CNAM', bytes([0])) + sub('CTDA', cond)
        rec = record('INFO', info, 0, i)
        topics += b'GRUP' + u32(len(rec) + 24) + u32(topic) + u32(7) + u32(0) + u32(0) + rec
    f += group('DLBR', branches) + group('DIAL', topics)
    return f

def main():
    args = sys.argv[1:]
    out = args[0]
    slots = int(args[args.index('--slots') + 1]) if '--slots' in args else (10 if '--legacy' in args else 20)
    data = build(slots, '--legacy' in args)
    open(out, 'wb').write(data)
    seq = os.path.join(os.path.dirname(os.path.abspath(out)), 'SEQ')
    os.makedirs(seq, exist_ok=True)
    open(os.path.join(seq, 'Wayfarer.seq'), 'wb').write(u32(QUST))
    print('wrote %s (%d bytes, %d slots%s)' % (out, len(data), slots, ', legacy layout' if '--legacy' in args else ''))

if __name__ == '__main__':
    main()
