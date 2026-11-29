# Tracking and VLM core

The personal traffic profile uses YOLO26, TrackTrack, CNN appearance ReID (`yolo26n-cls.pt`), sparse optical-flow GMC and temporal class stabilization. `IdentityResolver` conservatively maps a newly created raw tracker ID back to a canonical identity only when motion, size, class family and ambiguity gates pass. Otherwise it creates a new identity rather than risking a wrong label transfer.

Qwen3-VL-2B is the low-resource semantic profile; Qwen3-VL-4B 8-bit is the quality profile. Semantic work is asynchronous and never blocks tracker state publication.
