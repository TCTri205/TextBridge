# Compatibility Note

This skill uses:

- `COMPACT_HEAD.json` for low-token startup context
- `COMPACT_LOG.md` for append-only detailed task history

Legacy readers that only know `COMPACT.md` should migrate to `COMPACT_HEAD.json` first, then read `COMPACT_LOG.md` only when deep history is required.
