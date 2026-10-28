"""Native layout fingerprints for the supported Steam PC executable.

These are not object revisions. Independently executing the native schema
builders and CRC routine reproduced both constants. The wire signature is the
function's complemented return value, not its intermediate accumulator.
They are build specific.
"""
PLAYER_SCHEMA_FINGERPRINT = 0x92C3EE4D
WORLD_SCHEMA_FINGERPRINT = 0xA40308A3
SUPPORTED_EXECUTABLE_SHA256 = 'cdd757a2f3f123864539750c0dd194c76901eb997e66bc6cd5ec09d69a59c73a'
