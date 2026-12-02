# Evidence Schema

Evidence records use `evidence.v1` and are separate from semantic labels. Each record carries `evidence_id`, `session_id`, `canonical_track_id`, optional raw/persistent IDs, frame/timestamp, source/crop boxes, image hash, quality components, temporal distance, duplicate group, selection reason, source age and status.

Statuses:

- `candidate`: valid offer awaiting selection;
- `selected`: eligible for a semantic request;
- `rejected`: evaluated but not selected (quality, interval, duplicate or replacement margin);
- `expired`: removed after TTL;
- `invalid`: malformed image/bbox/crop.

Only `selected` records may appear in `evidence_refs` sent to semantic inference. An evidence record is not a verified label and does not create a persistent object identity. Image bytes are bounded runtime data; hashes and metadata are the durable provenance surface.
