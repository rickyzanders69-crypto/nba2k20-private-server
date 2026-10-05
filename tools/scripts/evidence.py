"""Offline, metadata-only capture analysis. No third-party Python dependencies."""
import argparse
import csv
import hashlib
import ipaddress
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIELDS = (
    'frame.number', 'frame.time_relative', 'ip.src', 'ip.dst',
    'ipv6.src', 'ipv6.dst', 'tcp.srcport', 'tcp.dstport',
    'udp.srcport', 'udp.dstport', 'dns.qry.name',
    'tls.handshake.extensions_server_name',
)


def local_output(value):
    """Constrain generated research data to the ignored project captures folder."""
    path = Path(value).resolve()
    base = (ROOT / 'captures').resolve()
    if base not in path.parents or path == base / 'README.md':
        raise ValueError('Output must be inside this project captures/ folder.')
    return path


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def analyze(stream, client_ips):
    clients = {str(ipaddress.ip_address(ip)) for ip in client_ips}
    reader = csv.DictReader(stream)
    if not reader.fieldnames or set(FIELDS) - set(reader.fieldnames):
        raise ValueError('Missing expected field headers; use the export command.')
    endpoints = {}
    rows = outbound = skipped = 0
    for row in reader:
        rows += 1
        if None in row or any(row.get(field) is None for field in FIELDS):
            raise ValueError('Malformed CSV row at record %s' % rows)
        source = row['ip.src'] or row['ipv6.src']
        target = row['ip.dst'] or row['ipv6.dst']
        if source not in clients or not target:
            skipped += 1
            continue
        target = str(ipaddress.ip_address(target))
        transport = 'tcp' if row['tcp.dstport'] else 'udp'
        port = row[transport + '.dstport']
        if not port:
            skipped += 1
            continue
        port = int(port)
        if not 1 <= port <= 65535:
            raise ValueError('Invalid destination port at record %s' % rows)
        frame = int(row['frame.number'])
        if frame < 1:
            raise ValueError('Invalid frame number')
        key = (target, port, transport)
        item = endpoints.setdefault(key, {
            'address': target, 'port': port, 'transport': transport,
            'outbound_packets': 0, 'first_frame': frame, 'last_frame': frame,
            'dns_queries': set(), 'tls_server_names': set(),
        })
        item['outbound_packets'] += 1
        item['first_frame'] = min(frame, item['first_frame'])
        item['last_frame'] = max(frame, item['last_frame'])
        for field, output in [('dns.qry.name', 'dns_queries'),
                              ('tls.handshake.extensions_server_name', 'tls_server_names')]:
            if row[field]:
                item[output].add(row[field])
        outbound += 1
    result = []
    for key in sorted(endpoints):
        item = endpoints[key]
        item['dns_queries'] = sorted(item['dns_queries'])
        item['tls_server_names'] = sorted(item['tls_server_names'])
        result.append(item)
    return {
        'schema_version': 1, 'rows': rows, 'outbound_packets': outbound,
        'skipped_rows': skipped, 'endpoints': result,
        'limitations': [
            'Host traffic only: packets are not attributed to NBA2K20.exe.',
            'DNS names describe queries sent to a resolver, not verified game endpoints.',
            'No payloads, authentication behavior, successful sessions, or game compatibility inferred.',
            'First field occurrence only; tunneled or multi-value packets may be incomplete.',
            'Addresses and names may be private: review before sharing.',
        ],
    }


def export_capture(capture, output, tshark):
    args = [tshark, '-n', '-r', str(capture), '-T', 'fields',
            '-E', 'header=y', '-E', 'separator=,', '-E', 'quote=d',
            '-E', 'occurrence=f']
    for field in FIELDS:
        args.extend(['-e', field])
    # Exclusive creation protects existing captures/reports from replacement.
    with output.open('x', encoding='utf-8', newline='') as stream:
        try:
            subprocess.run(args, stdout=stream, check=True)
        except (OSError, subprocess.CalledProcessError):
            stream.close()
            output.unlink()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    export = commands.add_parser('export', help='Read a saved capture through TShark')
    export.add_argument('input', type=Path)
    export.add_argument('--tshark', default='tshark')
    export.add_argument('--output', required=True)
    report = commands.add_parser('report', help='Summarize outbound metadata CSV')
    report.add_argument('input', type=Path)
    report.add_argument('--client-ip', action='append', required=True)
    report.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        output = local_output(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        if args.command == 'export':
            export_capture(args.input, output, args.tshark)
        else:
            with args.input.open(encoding='utf-8-sig', newline='') as stream:
                result = analyze(stream, args.client_ip)
            result['input_sha256'] = digest(args.input)
            with output.open('x', encoding='utf-8') as stream:
                json.dump(result, stream, indent=2, ensure_ascii=True)
                stream.write('\n')
        print('Created', output)
    except (OSError, ValueError, csv.Error, subprocess.CalledProcessError) as error:
        parser.exit(2, 'Error: %s\n' % error)


if __name__ == '__main__':
    main()
