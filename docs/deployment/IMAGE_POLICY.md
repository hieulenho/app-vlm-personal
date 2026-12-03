# Image Policy

Release images must use the personal `hieulenho/app-vlm-*` namespace, immutable version tags/digests, non-root runtime users, read-only model mounts, bounded writable runtime volumes, and no unnecessary host ports. `latest` is prohibited in release profiles. Internal services stay on private networks.

The current repository compose defaults still contain mutable tags for local compatibility; release operators must override them with pinned digests from `RELEASE_MANIFEST.md`. The selective Dockerfile hotfix copies are a packaging risk; Phase 10 requires the shared split base or a complete synchronized overlay containing all Phase 9 modules. Build-context drift must fail validation rather than silently shipping stale code.
