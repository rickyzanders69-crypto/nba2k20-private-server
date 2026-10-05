import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.scripts.evidence import FIELDS, ROOT, analyze, digest, export_capture, local_output


def fixture(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=FIELDS)
    writer.writeheader()
    for row in rows:
        writer.writerow({**dict.fromkeys(FIELDS, ''), **row})
    stream.seek(0)
    return stream


class EvidenceTests(unittest.TestCase):
    def test_direction_aggregation_and_no_payload_copy(self):
        rows = [
            {'frame.number': '1', 'ip.src': '192.0.2.1', 'ip.dst': '192.0.2.2',
             'tcp.dstport': '443', 'tls.handshake.extensions_server_name': 'synthetic.example'},
            {'frame.number': '2', 'ip.src': '192.0.2.2', 'ip.dst': '192.0.2.1', 'tcp.dstport': '50000'},
            {'frame.number': '3', 'ip.src': '192.0.2.1', 'ip.dst': '192.0.2.2', 'tcp.dstport': '443'},
        ]
        result = analyze(fixture(rows), ['192.0.2.1'])
        self.assertEqual(result['outbound_packets'], 2)
        self.assertEqual(result['skipped_rows'], 1)
        self.assertEqual(len(result['endpoints']), 1)
        self.assertEqual(result['endpoints'][0]['last_frame'], 3)
        self.assertEqual(result['endpoints'][0]['tls_server_names'], ['synthetic.example'])

    def test_ipv6_dns_queries_belong_to_resolver(self):
        result = analyze(fixture([{'frame.number': '4', 'ipv6.src': '2001:db8::1',
                                  'ipv6.dst': '2001:db8::2', 'udp.dstport': '53',
                                  'dns.qry.name': 'synthetic.example'}]), ['2001:db8::1'])
        self.assertEqual(result['endpoints'][0]['address'], '2001:db8::2')
        self.assertEqual(result['endpoints'][0]['dns_queries'], ['synthetic.example'])

    def test_rejects_bad_headers_and_port(self):
        with self.assertRaises(ValueError):
            analyze(io.StringIO('payload\nsecret\n'), ['192.0.2.1'])
        with self.assertRaises(ValueError):
            analyze(fixture([{'frame.number': '1', 'ip.src': '192.0.2.1',
                              'ip.dst': '192.0.2.2', 'tcp.dstport': '65536'}]), ['192.0.2.1'])

    def test_output_stays_in_ignored_folder(self):
        self.assertEqual(local_output(ROOT / 'captures' / 'report.json'), ROOT / 'captures' / 'report.json')
        for path in [ROOT / 'README.md', ROOT / 'captures' / '..' / 'docs' / 'bad.json',
                     ROOT / 'captures' / 'README.md']:
            with self.assertRaises(ValueError):
                local_output(path)

    def test_export_is_read_only_and_failure_cleans_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'input.pcapng'
            source.write_bytes(b'synthetic')
            before = digest(source)
            output = Path(directory) / 'metadata.csv'
            with patch('tools.scripts.evidence.subprocess.run', side_effect=FileNotFoundError):
                with self.assertRaises(FileNotFoundError):
                    export_capture(source, output, 'missing-tshark')
            self.assertFalse(output.exists())
            self.assertEqual(digest(source), before)
            output.write_text('keep')
            with self.assertRaises(FileExistsError):
                export_capture(source, output, 'missing-tshark')
            self.assertEqual(output.read_text(), 'keep')


if __name__ == '__main__':
    unittest.main()
