# Status Model

Inference semantics use exactly six result states:

- `pending`: evidence has been scheduled but no result is available.
- `candidate`: a result exists but does not meet the verification threshold.
- `verified`: the label passed the confidence and evidence gates.
- `rejected`: the result failed a taxonomy or confidence gate.
- `unknown`: the model could not establish a valid label; this is a valid result.
- `stale`: the result was superseded by a newer session, frame, revision, or timestamp.

## Allowed transitions

```text
pending -> candidate | verified | rejected | unknown | stale
candidate -> candidate | verified | rejected | unknown | stale
verified -> verified
rejected -> pending | candidate | verified (new evidence/revision)
unknown -> pending | candidate | verified (new evidence/revision)
stale -> pending | candidate | verified (new session/revision)
```

A result must not move to `verified` without `evidence_refs`. Candidate, unknown, rejected, and stale results never set the compatibility `accepted` flag.

## Legacy UI mapping

The compatibility adapter maps `verified` to `semantic_status: "accepted"`, `pending` to `"pending"`, `candidate` to `"waiting"`, and the remaining non-verified states to `"unknown"`. This preserves the current Blazor and browser behavior while exposing the normalized state as `semantic_state`.

## Stale protection

The gateway compares session, generation, label revision, frame, and timestamp before updating semantic cache. Older callbacks are discarded. A reset rotates the session and clears cache, so a result from a prior stream cannot overwrite a new stream.
