# C Sensor Processing Module

This module adds a small C-based sensor-processing layer to the Smart Campus IoT Monitoring Platform.

## What it demonstrates

- `struct` for sensor telemetry
- `enum` for sensor states
- pointer-based function parameters
- validation logic
- threshold-based anomaly detection
- state classification
- JSON-style output for integration with a higher-level application

## Build with MinGW GCC

Open PowerShell in this folder:

```powershell
gcc -Wall -Wextra -std=c11 sensor_processor.c main.c -o sensor_processor.exe
```

Run:

```powershell
.\sensor_processor.exe
```

Expected output is similar to:

```json
{"sensor_id":"C-SIM-001","temperature":34.50,"humidity":62.00,"air_quality":118.00,"noise":72.00,"status":"WARNING","alert_count":1}
```

## Important

This module is intentionally small. It should be integrated with the existing Flask application before claiming that the complete application is C-integrated.

The current Python/Flask application remains the main web platform.
