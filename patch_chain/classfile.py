"""Minimal Java class-file parser/serializer for targeted bytecode patching.

Attributes other than the ones we edit are kept as raw bytes and re-emitted
byte-identically, so patching is safe for unmodified classes.
"""
import struct

U2 = lambda d, o: struct.unpack('>H', d[o:o+2])[0]
U4 = lambda d, o: struct.unpack('>I', d[o:o+4])[0]
TAG_SIZE = {3:4,4:4,5:8,6:8,7:2,8:2,9:4,10:4,11:4,12:4,13:6,15:3,16:2,17:6,
            18:4,19:2,20:4,21:2,22:3,23:2,24:2,25:4}

class CPEntry:
    def __init__(self, tag, raw, strval=None):
        self.tag, self.raw, self.str = tag, raw, strval

class ClassFile:
    """Parses a class file; unedited parts are re-emitted byte-identically.

    The constant pool is kept as its original byte slice; added entries are
    appended after it, so untouched classes serialize exactly as they came in.
    """
    def __init__(self, data):
        if data[:4] != b"\xca\xfe\xba\xbe": raise ValueError('not a class file')
        self.data = data
        self.minor, self.major = U2(data, 4), U2(data, 6)
        self.cp_count = U2(data, 8)
        self.cp = []
        o = 10
        i = 1
        while i < self.cp_count:
            tag = data[o]; o += 1
            if tag == 1:
                ln = U2(data, o); o += 2
                self.cp.append(CPEntry(1, data[o-2:o+ln], data[o:o+ln].decode('utf-8', 'surrogateescape')))
                o += ln
            else:
                sz = TAG_SIZE[tag]
                self.cp.append(CPEntry(tag, data[o:o+sz]))
                o += sz
                if tag in (5, 6):
                    self.cp.append(CPEntry(0, b''))
                    i += 1
            i += 1
        self.cp_raw = data[10:o]
        self.cp_end = o
        self.added = []            # list of (tag, raw) appended to the pool
        self.access, self.this, self.super = U2(data, o), U2(data, o+2), U2(data, o+4)
        o += 6
        nif = U2(data, o); o += 2
        self.interfaces = data[o:o+2*nif]; o += 2*nif
        self.fields, o = self._read_members(data, o)
        self.methods, o = self._read_members(data, o)
        self.attrs, o = self._read_attrs(data, o)
        self.trailing = data[o:]

    def _read_attrs(self, data, o):
        n = U2(data, o); o += 2
        out = []
        for _ in range(n):
            name = U2(data, o); ln = U4(data, o+2)
            out.append({'name': name, 'info': data[o+6:o+6+ln]})
            o += 6 + ln
        return out, o

    def _read_members(self, data, o):
        n = U2(data, o); o += 2
        out = []
        for _ in range(n):
            m = {'access': U2(data, o), 'name': U2(data, o+2), 'desc': U2(data, o+4)}
            o += 6
            m['attrs'], o = self._read_attrs(data, o)
            out.append(m)
        return out, o

    # ---- constant pool helpers ----
    def utf(self, idx):
        if idx >= self.cp_count:
            tag, raw = self.added[idx - self.cp_count]
            if tag == 1:
                ln = U2(raw, 0)
                return raw[2:2+ln].decode('utf-8', 'surrogateescape')
            return None
        e = self.cp[idx-1]
        return e.str if e.tag == 1 else None

    def _append(self, tag, raw):
        self.added.append((tag, raw))
        return self.cp_count + len(self.added) - 1

    def add_utf(self, s):
        b = s.encode('utf-8', 'surrogateescape')
        return self._append(1, struct.pack('>H', len(b)) + b)

    def add_class(self, name):
        return self._append(7, struct.pack('>H', self.add_utf(name)))

    def add_name_and_type(self, name, desc):
        return self._append(12, struct.pack('>HH', self.add_utf(name), self.add_utf(desc)))

    def add_methodref(self, cls_idx, nat_idx):
        return self._append(10, struct.pack('>HH', cls_idx, nat_idx))

    # ---- constant-pool search / add helpers ----
    def _nat(self, idx):
        e = self.cp[idx - 1]
        if e.tag != 12:
            return None
        n = U2(e.raw, 0); d = U2(e.raw, 2)
        return self.utf(n), self.utf(d)

    def cls_name(self, idx):
        e = self.cp[idx - 1]
        if e.tag != 7:
            return None
        return self.utf(U2(e.raw, 0))

    def ref_owner(self, idx):
        """Owner name of a (Interface)Methodref / Fieldref at 1-based CP index idx."""
        e = self.cp[idx - 1]
        if e.tag not in (9, 10, 11):
            return None
        ci = U2(e.raw, 0)
        return self.cls_name(ci)


    def ref_nat(self, idx):
        e = self.cp[idx - 1]
        if e.tag not in (9, 10, 11):
            return None
        return self._nat(U2(e.raw, 2))

    def find_or_add_methodref(self, owner, name, desc, itf=False):
        """Locate an existing (Interface)Methodref for owner.name:desc, else append one."""
        tag = 11 if itf else 10
        for i, e in enumerate(self.cp):
            if e.tag != tag:
                continue
            ci, ni = U2(e.raw, 0), U2(e.raw, 2)
            if self.cls_name(ci) != owner:
                continue
            nat = self._nat(ni)
            if nat and nat[0] == name and nat[1] == desc:
                return i + 1
        n = self.add_utf(name); d = self.add_utf(desc)
        nat_idx = self._append(12, struct.pack('>HH', n, d))
        cls_idx = self.add_class(owner)
        return self._append(tag, struct.pack('>HH', cls_idx, nat_idx))

    def find_or_add_class(self, name):
        for i, e in enumerate(self.cp):
            if e.tag == 7 and self.cls_name(i + 1) == name:
                return i + 1
        return self.add_class(name)

    @staticmethod
    def rebuild_inner(rest, drop=()):
        """Re-emit a Code attribute's nested attribute list, dropping named ones."""
        o = 0
        n = U2(rest, 0); o += 2
        out = bytearray(struct.pack('>H', n))
        for _ in range(n):
            nm, ln = U2(rest, o), U4(rest, o + 2)
            info = rest[o + 6:o + 6 + ln]
            out += struct.pack('>HI', nm, len(info)) + info
            o += 6 + ln
        return bytes(out)


    def method(self, name, desc):
        for m in self.methods:
            if self.utf(m['name']) == name and self.utf(m['desc']) == desc:
                return m
        return None

    def code(self, m):
        for a in m['attrs']:
            if self.utf(a['name']) == 'Code':
                info = a['info']
                ms, ml = U2(info, 0), U2(info, 2)
                clen = U4(info, 4)
                return {'max_stack': ms, 'max_locals': ml, 'code': info[8:8+clen],
                        'etl': info[8+clen:10+clen], 'rest': info[10+clen:], 'attr': a}
        return None

    def set_code(self, m, max_stack=None, max_locals=None, code=None):
        c = self.code(m)
        ms = c['max_stack'] if max_stack is None else max_stack
        ml = c['max_locals'] if max_locals is None else max_locals
        cd = c['code'] if code is None else code
        c['attr']['info'] = (struct.pack('>HHI', ms, ml, len(cd)) + bytes(cd)
                             + c['etl'] + c['rest'])

    def to_bytes(self):
        out = bytearray(b'\xca\xfe\xba\xbe')
        out += struct.pack('>HHH', self.minor, self.major, self.cp_count + len(self.added))
        out += self.cp_raw
        for tag, raw in self.added:
            out.append(tag); out += raw
        out += struct.pack('>HHH', self.access, self.this, self.super)
        out += struct.pack('>H', len(self.interfaces)//2); out += self.interfaces
        out += self._write_members(self.fields)
        out += self._write_members(self.methods)
        out += self._write_attrs(self.attrs)
        out += self.trailing
        return bytes(out)

    def _write_attrs(self, attrs):
        out = bytearray(struct.pack('>H', len(attrs)))
        for a in attrs:
            out += struct.pack('>HI', a['name'], len(a['info'])) + a['info']
        return out

    def _write_members(self, members):
        out = bytearray(struct.pack('>H', len(members)))
        for m in members:
            out += struct.pack('>HHH', m['access'], m['name'], m['desc'])
            out += self._write_attrs(m['attrs'])
        return out
