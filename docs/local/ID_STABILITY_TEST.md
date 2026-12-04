# Local ID Stability Test

This is a review procedure, not a fabricated metric. Use a real screen-share or approved
video on the target laptop and keep raw media/logs outside git.

1. Start the core demo and record the session ID.
2. Present multiple objects across at least 15 minutes, including short occlusion and
   reappearance, similar objects in proximity, and a screen-share restart.
3. Inspect raw and canonical IDs, `identity_status`, `identity_gap_frames`, generation,
   semantic evidence refs, and pending/stale responses.
4. Confirm raw tracker IDs may change while a valid session-scoped canonical ID can be
   reattached only under the configured conservative gate.
5. Confirm person/bicycle/motorcycle or visually similar objects do not cross-reattach,
   and that a reset does not reuse state across sessions.
6. Record actual ID switches/reattach decisions and reviewer notes outside the repository.

Without the target GPU/runtime and real sequence, status is `HARDWARE_REQUIRED` or
`DATA_REQUIRED`; unit tests establish only contract behavior.
