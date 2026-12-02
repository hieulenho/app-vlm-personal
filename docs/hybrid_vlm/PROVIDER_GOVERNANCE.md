# Provider Governance

Providers must declare capabilities, health, model/license metadata, resource estimates and production approval. A provider cannot mark a result verified and cannot assign persistent identity.

Qwen profiles are existing production paths subject to upstream license review. LocateAnything is research/deferred capability only until NVIDIA license, remote-code, dependency and resource review is explicitly approved. Mock is test-only. Routing must fail closed or return unknown when governance gates fail.
