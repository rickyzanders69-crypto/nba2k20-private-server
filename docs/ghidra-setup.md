# Ghidra analysis setup

Official release: Ghidra 12.1.4 from
https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build

Verified archive SHA-256:
`ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db`

The archive and extracted tools stay under ignored captures/ghidra, outside the game
installation. Eclipse Temurin Java 21 is installed as the runtime prerequisite.
Do not commit downloaded tools, imported binaries, or Ghidra project databases.

Launch using captures/ghidra/ghidra_12.1.4_PUBLIC/ghidraRun.bat. If the launcher asks
for Java, select the installed Java 21 JDK directory. Create a non-shared analysis
project under captures/ghidra-projects/ and import NBA2K20.exe without changing its
installed copy. Database imports remain local and ignored.

First analysis target: the URL at file offset 0x2978870 documented in static-analysis.md.
Follow references to identify request construction and response parsing. Record reviewed
findings and provenance in docs/, distinguishing static interpretation from tested behavior.
Do not patch executable code, disable certificate validation, or export game binaries.

The initial headless import is saved as `captures/ghidra-projects/NBA2K20Research.gpr`.
Open that existing project in Ghidra to continue. Analysis is partial: see session-trace.md
for the timeout/error, recorded import addresses, and what remains unresolved.
