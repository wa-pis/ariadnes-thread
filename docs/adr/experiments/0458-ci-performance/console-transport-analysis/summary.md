# Retained partial console transport observation

Exact final `be8c0dd`, run52378517425. The archived6312233-byte log has SHA256 `cc2e929ea1bd6fa0ebb39f892e75c67db70b31d9cf7dd8e0de5b9694b010a353` and ends at2026-12-28T21:56:41.8848040Z. It is an old partial segment, not current live progress.

For the long `test_r1_oem_reader.py::test_file_limits_and_truncation` parameter node, consecutive console parts1–870 of993 are retained. The first is timestamped21:56:21.5870704Z; part870 is timestamped21:56:41.8848040Z: a recorded span of **20.297734s**.

The unchanged `console_write` implementation splits one JSON-encoded original line into4032-character payloads and flushes each part. Thus the retained870 nonfinal parts represent **3,507,840 payload characters**. The declared993-part line has more than3,999,744 and at most4,003,776 encoded characters. The mean recorded interval over869 observed gaps is **23.358ms**.

This establishes a measurable console emission/ingestion span. It does not isolate transport blocking from runner scheduling, buffering, redaction or test work. The line ends outside the retained segment, so its complete elapsed time remains unknown; an extrapolated~23s must not be presented as an observed full-line duration. Full phase artifacts are still required. No remaining-progress or whole-suite-time estimate is inferred.
