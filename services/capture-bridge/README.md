# VLM CaptureBridge for Windows

CaptureBridge runs on the **Windows machine B that has the HDMI/USB capture card**. The VLM Docker container reads its MJPEG endpoint. Laptop A sends its extended desktop over HDMI and opens the VLM web interface over LAN. The Windows bridge is not required on A.

The published `CaptureBridge.exe` is self-contained: customers do not install Python, OpenCV or FFmpeg. FFmpeg is bundled to open the exact DirectShow moniker selected by the user. There is no implicit webcam selection or frame recording.

## Command line

```powershell
.\CaptureBridge.exe --list-devices
.\CaptureBridge.exe --list-formats --device '<stable id from the JSON list>'
.\CaptureBridge.exe --device '<stable id>' --host 127.0.0.1 --port 18090 --width 1280 --height 720 --fps 30 --instance-id '<per-install id>' --pid-file 'C:\absolute\install\bridge.pid' --control-token '<per-install random token>'
```

Device listing returns `{ "version": "...", "devices": [{"id":"@device_pnp_...", "name":"USB Capture", "type":"video", "capabilities_confirmed":true}] }`. Always persist the stable `id`; the same friendly name can identify several devices. Devices whose capabilities could not be queried are included with `capabilities_confirmed:false`; selecting one requires the normal open/health validation.

The online Windows installer owns process startup, stop and optional sign-in launch. It must invoke `Start-Process -WindowStyle Hidden`, use a per-install PID file and verify `/health.instance_id` before controlling the process. It must not kill unrelated FFmpeg or Python processes.

## HTTP

- `GET /stream.mjpg`: multipart MJPEG, latest-frame-only. Docker Desktop source URL: `http://host.docker.internal:18090/stream.mjpg` when installed at the default bridge port.
- `GET /health`: JSON with instance identity/PID, device, connection state, requested capture format, observed bridge FPS, last frame age, reconnect count and errors. HTTP 200 alone does not mean the source is ready: inspect `success`.
- `GET /devices`: the current DirectShow device list.
- `POST /stop`, header `Authorization: Bearer <control-token>`: graceful bridge shutdown. Disabled when no control token was supplied.

The default bind is loopback. The bridge is a local feed for the Docker backend; LAN clients open the **VLM app's port**, not the bridge's control endpoint. Verify `host.docker.internal` access on the receiving Windows machine and avoid exposing bridge controls to the LAN.

The capture process is restarted after device loss, format rejection or a period with no frames. Errors remain visible in `/health`. It retains a single encoded frame and continually drains FFmpeg output, so slow HTTP clients do not create a growing Python frame queue. A capture card that emits a static “no signal” image can still produce valid frames; identifying that content is device-specific and is not reported as a reliably detected HDMI link state.

## Testing and limits

`--test-pattern` selects an explicit generated source and is marked `source_kind:test-pattern` in health. It is intended for repeatable transport tests; it is not an HDMI capture hardware test. No timestamps or barcodes are painted into normal capture frames.

```powershell
python -m unittest tests.test_capture_bridge -v
python capture-bridge\test_packaged.py
python capture-bridge\test_docker_transport.py --docker 'C:\path\to\docker.exe' --image 'existing-local-image-with-python'
python capture-bridge\test_packaged_soak.py --seconds 480
.\CaptureBridge.exe --test-pattern --port 18191 --width 320 --height 240 --fps 10
```

The packaged checks use only the explicit synthetic source, verify changing JPEG frames and authenticated shutdown, and leave JSON evidence in `dist`. The Docker transport check creates one temporary `--rm` container without publishing ports, mounting data, or starting the app. The soak check requires more than 450 seconds and verifies the bridge remains healthy with one retained frame.

Device format support, EDID/Extend recognition, USB bandwidth, the card's buffering, unplug/replug behavior and complete end-to-end latency must also be tested with the actual capture hardware. Reading a device list does not open or record it.

## Developer build

Run `build.ps1` with a local Python 3.12 interpreter. It creates a workspace virtualenv containing build-only PyInstaller and packages a pinned FFmpeg LGPL binary. Vendored binary integrity is checked before building. Release metadata/third-party license texts accompany the executable. This development dependency does not become a customer prerequisite.
