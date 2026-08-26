import json
import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Use the Windows executable locally, but the Linux executable on Render.
WINDOWS_EXECUTABLE = PROJECT_ROOT / "c_sensor" / "sensor_processor.exe"
LINUX_EXECUTABLE = PROJECT_ROOT / "c_sensor" / "sensor_processor"

if WINDOWS_EXECUTABLE.exists():
    C_EXECUTABLE = WINDOWS_EXECUTABLE
else:
    C_EXECUTABLE = LINUX_EXECUTABLE


def process_sensor_reading(
    sensor_id,
    temperature,
    humidity,
    air_quality,
    noise,
):
    """
    Send sensor data to the C processing module and
    return the evaluated result as a Python dictionary.
    """

    command = [
        str(C_EXECUTABLE),
        str(temperature),
        str(humidity),
        str(air_quality),
        str(noise),
        str(sensor_id),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )

        return json.loads(result.stdout)

    except FileNotFoundError as exc:
        raise RuntimeError(
            f"C sensor processor executable not found: {C_EXECUTABLE}"
        ) from exc

    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"C sensor processor failed: {exc.stderr.strip()}"
        ) from exc

    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "C sensor processor returned invalid JSON."
        ) from exc