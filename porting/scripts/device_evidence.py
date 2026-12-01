#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline, read-only inventory of an ADB capture. Never exports images/addresses.

Needs pyelftools; compressed vendor ramdisks also need lz4 (or gzip).
Image layouts: AOSP system/tools/mkbootimg include/bootimg/bootimg.h.
The output is static evidence, not proof that a module can load on a new kernel.
"""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import struct
import subprocess
import tarfile
from elftools.elf.elffile import ELFFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def span(data, offset, size):
    if offset < 0 or size < 0 or offset + size > len(data):
        raise ValueError('Image/section range exceeds available bytes')
    return data[offset:offset + size]


def align(value, alignment=4096):
    if alignment <= 0 or alignment & (alignment - 1):
        raise ValueError('Invalid image page size')
    return (value + alignment - 1) & -alignment


def cstring(data):
    return data.split(b'\0', 1)[0].decode('utf-8', 'replace')


def module(data, path):
    if path.endswith('.gz'):
        data = gzip.decompress(data)
    elf = ELFFile(io.BytesIO(data))
    if elf.elfclass != 64 or not elf.little_endian or elf['e_machine'] != 'EM_AARCH64':
        raise ValueError('Expected ARM64 little-endian ELF module: ' + path)
    section = elf.get_section_by_name('.modinfo')
    if section is None:
        raise ValueError('No module metadata: ' + path)
    info = defaultdict(list)
    for item in section.data().split(b'\0'):
        k, sep, v = item.partition(b'=')
        if sep:
            info[k.decode()].append(v.decode('utf-8', 'replace'))
    symtab = elf.get_section_by_name('.symtab')
    if symtab is None:
        raise ValueError('No ELF symbol table: ' + path)
    imports = sorted({s.name for s in symtab.iter_symbols()
                      if s['st_shndx'] == 'SHN_UNDEF' and s.name})
    versions = {}
    vs = elf.get_section_by_name('__versions')
    if vs is not None:
        raw = vs.data()
        if len(raw) % 64:
            raise ValueError('Unsupported legacy modversion record size: ' + path)
        for off in range(0, len(raw), 64):
            crc, = struct.unpack_from('<Q', raw, off)
            name = cstring(raw[off + 8:off + 64])
            if name in versions and versions[name] != f'{crc:08x}':
                raise ValueError('Duplicate CRC conflict inside ' + path)
            versions[name] = f'{crc:08x}'
    name = info.get('name', [PurePosixPath(path).name.split('.ko')[0]])[0]
    return {'path': path, 'name': name.replace('-', '_'), 'sha256': digest(data),
            'elf_size': len(data), 'vermagic': info.get('vermagic', [''])[0],
            'depends': sorted({x.replace('-', '_') for v in info.get('depends', [])
                               for x in v.split(',') if x}),
            'license': info.get('license', []), 'undefined_symbols': imports,
            'symbol_versions': versions}


def unpack_ramdisk(data):
    if data.startswith(b'\x1f\x8b'):
        return gzip.decompress(data), 'gzip'
    if data.startswith((b'\x02\x21\x4c\x18', b'\x04\x22\x4d\x18')):
        result = subprocess.run(['lz4', '-d', '-c'], input=data,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        return result.stdout, 'lz4'
    if data.startswith((b'070701', b'070702')):
        return data, 'newc'
    raise ValueError('Unsupported ramdisk compression')


def cpio_entries(data):
    """Walk newc archives in memory; do not materialize paths or symlinks."""
    offset = 0
    while offset < len(data):
        while offset < len(data) and data[offset] == 0:
            offset += 1
        if offset == len(data):
            return
        start = offset
        h = span(data, start, 110)
        if h[:6] not in (b'070701', b'070702'):
            raise ValueError('Unsupported/truncated cpio header')
        fields = [int(h[6 + i * 8:14 + i * 8], 16) for i in range(13)]
        mode, size, namesize = fields[1], fields[6], fields[11]
        name_bytes = span(data, start + 110, namesize)
        if not namesize or not name_bytes.endswith(b'\0'):
            raise ValueError('Invalid cpio filename')
        name = cstring(name_bytes)
        offset = align(start + 110 + namesize, 4)
        content = span(data, offset, size)
        offset = align(offset + size, 4)
        if h[:6] == b'070702' and sum(content) & 0xffffffff != fields[12]:
            raise ValueError('cpio CRC mismatch')
        if name != 'TRAILER!!!':
            yield name, mode, content


def boot_header(data):
    if data[:8] != b'ANDROID!':
        raise ValueError('Not an Android boot image')
    version, = struct.unpack_from('<I', span(data, 40, 4))
    if version not in (3, 4):
        raise ValueError('Only boot header v3/v4 supported')
    kernel, ramdisk, os_version, header_size = struct.unpack_from('<4I', data, 8)
    if header_size != (1584 if version == 4 else 1580):
        raise ValueError('Unexpected boot header size')
    span(data, 4096, kernel)
    span(data, 4096 + align(kernel), ramdisk)
    return {'header_version': version, 'page_size': 4096, 'kernel_size': kernel,
            'ramdisk_size': ramdisk, 'os_version_encoded': os_version,
            'signature_size': struct.unpack_from('<I', data, 1580)[0] if version == 4 else 0}


def vendor_header(data):
    if data[:8] != b'VNDRBOOT':
        raise ValueError('Not a vendor boot image')
    version, page, _, _, ramdisk_size = struct.unpack_from('<5I', data, 8)
    if version != 4:
        raise ValueError('Only vendor boot v4 supported')
    header_size, dtb_size = struct.unpack_from('<II', data, 2096)
    table_size, count, entry_size, bootconfig_size = struct.unpack_from('<4I', data, 2112)
    if header_size != 2128 or entry_size < 108 or table_size != count * entry_size:
        raise ValueError('Malformed vendor boot v4 table')
    ramdisk = span(data, align(header_size, page), ramdisk_size)
    dtb_offset = align(header_size, page) + align(ramdisk_size, page)
    dtb = span(data, dtb_offset, dtb_size)
    table_offset = dtb_offset + align(dtb_size, page)
    table = span(data, table_offset, table_size)
    bootconfig = span(data, table_offset + align(table_size, page), bootconfig_size)
    fragments = []
    for index in range(count):
        e = span(table, index * entry_size, entry_size)
        size, offset, kind = struct.unpack_from('<3I', e)
        fragments.append(({'index': index, 'size': size, 'offset': offset, 'type': kind,
                           'name': cstring(e[12:44]),
                           'board_id': list(struct.unpack_from('<16I', e, 44))},
                          span(ramdisk, offset, size)))
    return {'header_version': version, 'page_size': page, 'ramdisk_size': ramdisk_size,
            'dtb_size': dtb_size, 'dtb_sha256': digest(dtb),
            'bootconfig_size': bootconfig_size, 'bootconfig_sha256': digest(bootconfig),
            'fragments': [f for f, _ in fragments]}, fragments


def dtbo_header(data):
    fields = struct.unpack_from('>8I', span(data, 0, 32))
    magic, total, header, entry, count, offset, page, version = fields
    if magic != 0xd7b7ab1e or header != 32 or entry < 32 or total > len(data):
        raise ValueError('Malformed DTBO table')
    entries = []
    for index in range(count):
        size, pos, ident, revision, *custom = struct.unpack_from('>8I', span(data, offset + index * entry, 32))
        blob = span(data[:total], pos, size)
        if blob[:4] != b'\xd0\x0d\xfe\xed':
            raise ValueError('DTBO entry is not a device tree')
        entries.append({'index': index, 'size': size, 'id': ident, 'revision': revision,
                        'custom': custom, 'sha256': digest(blob)})
    return {'page_size': page, 'version': version, 'entries': entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    capture, out = args.capture, args.output
    manifest = json.loads((capture / 'capture.json').read_text())
    if not manifest.get('complete'):
        raise ValueError('Capture is incomplete')
    evidence = []
    for rec in manifest['records']:
        name = rec['file']
        if Path(name).name != name:
            raise ValueError('Unsafe capture manifest path')
        content = (capture / name).read_bytes()
        if len(content) != rec['size'] or digest(content) != rec['sha256']:
            raise ValueError('Capture hash mismatch: ' + name)
        evidence.append({k: rec[k] for k in ['file', 'size', 'sha256']})
    modules, loads = [], {}
    with tarfile.open(capture / 'modules.tar.gz') as archive:
        for member in archive:
            if not member.isfile():
                continue
            path = member.name
            if path.endswith(('.ko', '.ko.gz')):
                modules.append(module(archive.extractfile(member).read(), path))
            elif PurePosixPath(path).name == 'modules.load':
                loads[path] = archive.extractfile(member).read().decode().splitlines()
    vendor_image = (capture / 'vendor_boot_a.img').read_bytes()
    vendor, fragments = vendor_header(vendor_image)
    for info, compressed in fragments:
        try:
            data, compression = unpack_ramdisk(compressed)
        except subprocess.CalledProcessError as error:
            # Record this observed repacker defect; never silently repair an image.
            if len(fragments) != 1 or info['offset'] != 0 or info['size'] >= vendor['ramdisk_size']:
                raise
            offset = align(2128, vendor['page_size'])
            full = span(vendor_image, offset, vendor['ramdisk_size'])
            data, compression = unpack_ramdisk(full)
            info['analysis_fallback'] = {
                'reason': 'Declared fragment truncates compressed stream; full header ramdisk area decodes.',
                'declared_decode_error': error.stderr.decode('utf-8', 'replace').strip(),
                'additional_bytes': len(full) - len(compressed),
                'analysis_size': len(full), 'analysis_sha256': digest(full),
                'image_modified': False}
        info['compression'] = compression
        for path, mode, content in cpio_entries(data):
            if mode & 0o170000 != 0o100000:
                continue
            origin = f'vendor_boot/fragment-{info["index"]}/{path}'
            if path.endswith(('.ko', '.ko.gz')):
                modules.append(module(content, origin))
            elif PurePosixPath(path).name == 'modules.load':
                loads[origin] = content.decode().splitlines()
    init_image = (capture / 'init_boot_a.img').read_bytes()
    init = boot_header(init_image)
    init_ramdisk = span(init_image, 4096 + align(init['kernel_size']), init['ramdisk_size'])
    init_data, init['compression'] = unpack_ramdisk(init_ramdisk)
    for path, mode, content in cpio_entries(init_data):
        if mode & 0o170000 == 0o100000 and path.endswith(('.ko', '.ko.gz')):
            modules.append(module(content, 'init_boot/' + path))
    loaded = {line.split()[0] for line in (capture / 'proc-modules.txt').read_text().splitlines()}
    available = {m['name'] for m in modules}
    for mod in modules:
        mod['name_observed_loaded'] = mod['name'] in loaded
    crcs = defaultdict(lambda: defaultdict(list))
    for mod in modules:
        for symbol, crc in mod['symbol_versions'].items():
            crcs[symbol][crc].append(mod['path'])
    conflicts = {s: dict(v) for s, v in crcs.items() if len(v) > 1}
    summary = {'schema_version': 1, 'evidence_type': 'offline static inventory plus proc/modules snapshot',
               'capture': evidence, 'modules': len(modules), 'module_names': len(available),
               'locations': dict(Counter(m['path'].split('/')[0] for m in modules)),
               'vermagic_counts': dict(Counter(m['vermagic'] for m in modules)),
               'observed_loaded_count': len(loaded), 'loaded_not_in_capture': sorted(loaded - available),
               'distinct_versioned_symbols': len(crcs), 'crc_conflict_count': len(conflicts),
               'crc_conflicts': conflicts,
               'dependencies_not_in_capture': sorted({d for m in modules for d in m['depends']} - available),
               'boot': boot_header((capture / 'boot_a.img').read_bytes()),
               'init_boot': init,
               'vendor_boot': vendor, 'dtbo': dtbo_header((capture / 'dtbo_a.img').read_bytes()),
               'limits': ['Not a 6.18 module-load test or ABI compatibility proof.',
                          'Loaded snapshot may change; a matching loaded name does not identify which duplicate artifact was loaded.',
                          'Raw images, DTBs, command lines and kallsyms addresses are not exported.',
                          'REA provider unavailable; analysis uses ELF metadata, not decompilation.']}
    out.mkdir(parents=True, exist_ok=True)
    for filename, data in [('summary.json', summary), ('modules.json', sorted(modules, key=lambda m: m['path'])),
                           ('modules-load.json', loads)]:
        (out / filename).write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')
    with (out / 'modules.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['path', 'name', 'sha256', 'vermagic', 'loaded_name_observed', 'imports', 'versioned_symbols', 'depends'])
        for m in sorted(modules, key=lambda m: m['path']):
            w.writerow([m['path'], m['name'], m['sha256'], m['vermagic'], m['name_observed_loaded'],
                        len(m['undefined_symbols']), len(m['symbol_versions']), ','.join(m['depends'])])
    print(json.dumps({k: summary[k] for k in ['modules', 'locations', 'vermagic_counts', 'observed_loaded_count',
                                              'loaded_not_in_capture', 'distinct_versioned_symbols',
                                              'crc_conflict_count', 'dependencies_not_in_capture']}, indent=2))


if __name__ == '__main__':
    main()
