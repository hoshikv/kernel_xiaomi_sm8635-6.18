# SPDX-License-Identifier: GPL-2.0-only
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import device_evidence as evidence


def newc(name, body=b'', checksum=False):
    encoded = name.encode() + b'\0'
    fields = [1, 0o100644, 0, 0, 1, 0, len(body), 0, 0, 0, 0, len(encoded),
              sum(body) & 0xffffffff if checksum else 0]
    header = (b'070702' if checksum else b'070701') + ''.join(f'{v:08x}' for v in fields).encode()
    data = header + encoded
    data += b'\0' * (-len(data) % 4)
    data += body
    return data + b'\0' * (-len(data) % 4)


class DeviceEvidenceTests(unittest.TestCase):
    def test_truncated_and_negative_ranges_rejected(self):
        for offset, size in [(-1, 1), (0, -1), (1, 3)]:
            with self.assertRaises(ValueError):
                evidence.span(b'abc', offset, size)

    def test_newc_concatenated_archives_and_crc(self):
        data = newc('one', b'hello', True) + newc('TRAILER!!!')
        data += b'\0' * 32 + newc('two', b'world') + newc('TRAILER!!!')
        self.assertEqual([(n, b) for n, _, b in evidence.cpio_entries(data)],
                         [('one', b'hello'), ('two', b'world')])
        corrupted = newc('one', b'hello', True).replace(b'hello', b'jello')
        with self.assertRaisesRegex(ValueError, 'CRC mismatch'):
            list(evidence.cpio_entries(corrupted))

    def test_newc_truncated_body_rejected(self):
        with self.assertRaises(ValueError):
            list(evidence.cpio_entries(newc('one', b'data')[:-2]))

    def test_boot_v4_header_bounds(self):
        data = bytearray(4096)
        data[:8] = b'ANDROID!'
        struct.pack_into('<4I', data, 8, 0, 0, 0, 1584)
        struct.pack_into('<I', data, 40, 4)
        self.assertEqual(evidence.boot_header(data)['header_version'], 4)
        struct.pack_into('<I', data, 8, 1)
        with self.assertRaises(ValueError):
            evidence.boot_header(data)

    def test_vendor_table_span_rejected(self):
        data = bytearray(4096)
        data[:8] = b'VNDRBOOT'
        struct.pack_into('<5I', data, 8, 4, 4096, 0, 0, 0)
        struct.pack_into('<II', data, 2096, 2128, 0)
        struct.pack_into('<4I', data, 2112, 108, 1, 108, 0)
        with self.assertRaises(ValueError):
            evidence.vendor_header(data)


if __name__ == '__main__':
    unittest.main()
