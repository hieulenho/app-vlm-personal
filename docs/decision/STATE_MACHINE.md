# Decision State Machine

Allowed output statuses remain `pending`, `candidate`, `verified`, `rejected`, `unknown`, and `stale`.

Normal policy paths are:

```text
pending -> candidate | unknown | rejected | stale
candidate -> pending | candidate | unknown | rejected | stale
candidate -> verified  (only with explicit review/evidence prerequisite)
unknown -> candidate | pending | unknown | stale
rejected -> rejected | stale
verified -> verified | stale
stale -> stale
```

Transitions are reason-coded and idempotent. A stale generation, session, revision, or expired evidence cannot overwrite a newer result. Decision policy never creates human verification and never changes `persistent_object_id`.
