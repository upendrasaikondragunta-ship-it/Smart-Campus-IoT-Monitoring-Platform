#include <stdio.h>
#include "sensor_processor.h"

int validate_reading(const SensorReading *reading)
{
    if (reading == NULL) {
        return 0;
    }

    if (reading->temperature < -50.0f || reading->temperature > 100.0f) {
        return 0;
    }

    if (reading->humidity < 0.0f || reading->humidity > 100.0f) {
        return 0;
    }

    if (reading->air_quality < 0.0f || reading->noise < 0.0f) {
        return 0;
    }

    return 1;
}

SensorEvaluation evaluate_sensor(const SensorReading *reading,
                                  const Thresholds *thresholds)
{
    SensorEvaluation result = {SENSOR_NORMAL, 0};

    if (!validate_reading(reading) || thresholds == NULL) {
        result.state = SENSOR_WARNING;
        result.alert_count = 1;
        return result;
    }

    if (reading->temperature < thresholds->temperature_min ||
        reading->temperature > thresholds->temperature_max) {
        result.alert_count++;
    }

    if (reading->humidity < thresholds->humidity_min ||
        reading->humidity > thresholds->humidity_max) {
        result.alert_count++;
    }

    if (reading->air_quality > thresholds->air_quality_max) {
        result.alert_count++;
    }

    if (reading->noise > thresholds->noise_max) {
        result.alert_count++;
    }

    if (result.alert_count > 0) {
        result.state = SENSOR_WARNING;
    }

    return result;
}

const char *state_to_string(SensorState state)
{
    switch (state) {
        case SENSOR_NORMAL:
            return "NORMAL";
        case SENSOR_WARNING:
            return "WARNING";
        case SENSOR_OFFLINE:
            return "OFFLINE";
        default:
            return "UNKNOWN";
    }
}
