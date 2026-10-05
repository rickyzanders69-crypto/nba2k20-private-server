# Local evidence workflow

Run commands from the project root. All generated outputs go into this project's
ignored `captures/` folder. Do not replace game files, alter hosts/DNS routing, install
certificates, disable TLS checks, or edit saves as part of this milestone.

## 1. Record the attempt

Copy `docs/attempt-template.md` to `captures/attempt-001.md`. Record the PC game build
as displayed by the game or launcher, launch method, Windows version, and local time
including timezone. Record the mode, exact error text, and the client IPv4/IPv6 addresses
used during this attempt. Keep account identifiers out of shared notes.

## 2. Collect a short baseline and attempt

If Wireshark is already available, select the active network interface and make a short
baseline capture before opening the game. Save as `captures/baseline-001.pcapng`.
Then start another capture, launch the game normally, try MyCAREER once, note the times
and error, and stop promptly. Save as `captures/attempt-001.pcapng`. Repeat separately
for MyPARK if the UI permits. These are host captures, so unrelated app traffic can appear.
No capture software was installed by this continuation.

To corroborate TCP connections while the game runs, a read-only PowerShell snapshot is:

```powershell
$gameProcess = Get-Process -Name NBA2K20 -ErrorAction Stop
Get-NetTCPConnection -OwningProcess $gameProcess.Id |
    Select-Object LocalAddress,LocalPort,RemoteAddress,RemotePort,State |
    Export-Csv -NoTypeInformation -Path captures/attempt-001-tcp.csv
```

Check the actual process name if that lookup fails. This snapshot can miss short-lived
connections and does not identify UDP peers. Timing and process ownership corroborate
traffic; destination appearance by itself is not game attribution.

## 3. Export metadata and summarize

Use Python 3.10+ and TShark from your existing Wireshark installation. Supply its full
path if it is not on PATH. The exporter reads a saved capture, disables name resolution,
and selects network fields only, using the official
[TShark field-export options](https://www.wireshark.org/docs/man-pages/tshark.html).
Raw payloads, URLs, cookies, and authorization headers are not selected.

```powershell
python tools/scripts/evidence.py export captures/attempt-001.pcapng --tshark 'C:\Program Files\Wireshark\tshark.exe' --output captures/attempt-001-metadata.csv
python tools/scripts/evidence.py report captures/attempt-001-metadata.csv --client-ip 192.0.2.10 --output captures/attempt-001-report.json
```

Replace the example client IP with the address recorded in step 1. Repeat `--client-ip`
for additional active addresses. Use different output filenames on subsequent runs;
existing files are never overwritten. Run the same commands on the baseline capture.
Both commands restrict outputs to this project's `captures/` folder.

### Windows capture prerequisites

Wireshark/TShark and Npcap are separate prerequisites for this live capture workflow.
On this PC, TShark 4.6.8 is installed at `C:\Program Files\Wireshark\tshark.exe`.
Npcap is installed and its service and local capture were verified on October 5, 2026.
Download Npcap only from [its official site](https://npcap.com/).
Do not add installers to Git. Complete its installer and any Windows prompts yourself.

After installation, verify local adapters are available:

```powershell
& 'C:\Program Files\Wireshark\tshark.exe' -D
```

An Npcap missing-library warning or a list containing only remote/external capture
helpers means local recording is not ready. Select the active Ethernet or Wi-Fi adapter
for the experiment; the loopback adapter alone will not show ordinary Internet traffic.

The JSON report groups outbound packets by destination IP, port, and transport, with
frame references, observed DNS query names and TLS server names. Its SHA-256 identifies
the input metadata CSV, not the original packet capture. DNS queries belong to resolver
traffic and do not establish name-to-IP mappings. Reports are metadata reductions,
not guaranteed anonymization; hostnames and addresses can still reveal private information.

## 4. Promote only reviewed findings

Compare baseline and attempt reports, match frames to the attempt time window and
process snapshot, and repeat the attempt. Add reviewed observations to `docs/endpoints.md`
and `docs/research-notes.md`, citing a local capture identifier and frame numbers.
Keep candidate traffic separate from confirmed game traffic. Do not commit raw reports
or capture files. Review `git diff --cached` before any commit.

Encrypted traffic alone does not reveal the required response schema. The next server
implementation needs a verified protocol fixture and documented expected behavior.

## 5. Check the toolkit

```powershell
python -m unittest discover -s tests -v
```

Tests use synthetic reserved IP addresses and example hostnames. They do not launch
the game or contact any network service.
