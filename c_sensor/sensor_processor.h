#ifndef SENSOR_PROCESSOR_H
#define SENSOR_PROCESSOR_H

typedef struct {
    char sensor_id[32];
    float temperature;
    float humidity;
    float air_quality;
    float noise;
} SensorReading;

typedef enum {
    SENSOR_NORMAL = 0,
    SENSOR_WARNING = 1,
    SENSOR_OFFLINE = 2
} SensorState;

typedef struct {
    float temperature_min;
    float temperature_max;
    float humidity_min;
    float humidity_max;
    float air_quality_max;
    float noise_max;
} Thresholds;

typedef struct {
    SensorState state;
    int alert_count;
} SensorEvaluation;

int validate_reading(const SensorReading *reading);
SensorEvaluation evaluate_sensor(const SensorReading *reading,
                                  const Thresholds *thresholds);

const char *state_to_string(SensorState state);

#endif
