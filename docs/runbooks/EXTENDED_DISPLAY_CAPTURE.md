# Extended display capture

Open the personal app on `http://localhost:18080`, select **Màn hình mở rộng (máy phát triển)**, and approve the browser display-share dialog by selecting the secondary monitor. Do not select the application window. Keep the browser on the primary display to avoid feedback loops. Use Low-Latency for a responsive operator view and Balanced/Quality only when the laptop can sustain the extra encode and inference cost.

Stopping browser sharing stops the capture session and clears the active stream. Direct HDMI/USB CaptureBridge remains a separate source and is not required for this personal mode.
