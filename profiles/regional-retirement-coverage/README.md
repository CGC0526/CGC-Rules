# Frozen retirement coverage evidence (not subscriptions)

The two compressed witnesses are non-published build inputs copied byte-for-byte
from the selector payloads of the v4.0.0 Fixed release, committed as compressed
offline regression evidence. They are not active rules, are never emitted to the
catalog or release tree, and do not have subscription URLs. Their decompressed
digests must match the exact retirement registry. The compiler checks that every
old match remains covered in the replacement's same client and format.
