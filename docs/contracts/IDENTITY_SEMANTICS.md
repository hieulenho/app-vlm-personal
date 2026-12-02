# Identity Semantics

## Three distinct identifiers

### `raw_track_id`
A temporary integer assigned by the tracker. It may change after occlusion, tracker reset, scene changes, or tracker implementation changes. It is useful for debugging and association evidence only.

### `canonical_track_id`
A session-scoped identifier emitted by `IdentityResolver`, formatted as `<session_id>:t<sequence>`. The sequence is monotonic and independent of the raw tracker number. A short-gap reattachment may change `raw_track_id` while retaining this canonical ID.

The legacy integer `track_id` remains a UI projection of the canonical local sequence. It must not be treated as globally unique.

### `persistent_object_id`
A long-lived identifier owned by a future persistence/object registry. It is `null` unless an explicit binding is supplied. The system must never calculate it from a raw ID, canonical ID, bounding box, label, or hash of a session event.

## Session isolation

Each tracker session owns its resolver, lost-track pool, canonical namespace, and generation counter. A new session or reset cannot reattach to a previous session's lost tracks. Semantic caches use the session-scoped canonical ID and are fenced by the session/generation boundary.

## Reattachment

A raw ID change may preserve a canonical ID only when motion, size, class-family, score, and ambiguity gates pass. Otherwise a new canonical sequence is allocated. An ambiguous match is not silently merged.

## Persistence rule

Binding a persistent ID is an explicit operation and is outside realtime inference. Until that operation exists, every realtime event exposes `persistent_object_id: null`.
