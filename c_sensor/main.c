#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sensor_processor.h"

int main(int argc, char *argv[])
{
    if (argc != 6) {
        fprintf(stderr,
                "Usage: sensor_processor <temperature> <humidity> "
                "<air_quality> <noise> <sensor_id>\n");
        return 1;
    }

    SensorReading reading;

    strncpy(reading.sensor_id, argv[5], sizeof(reading.sensor_id) - 1);
    reading.sensor_id[sizeof(reading.sensor_id) - 1] = '\0';

    reading.temperature = (float)atof(argv[1]);
    reading.humidity = (float)atof(argv[2]);
    reading.air_quality = (float)atof(argv[3]);
    reading.noise = (float)atof(argv[4]);

    Thresholds thresholds = {
        18.0f,   /* temperature minimum */
        32.0f,   /* temperature maximum */
        25.0f,   /* humidity minimum */
        75.0f,   /* humidity maximum */
        150.0f,  /* air quality maximum */
        75.0f    /* noise maximum */
    };

    SensorEvaluation evaluation =
        evaluate_sensor(&reading, &thresholds);

    printf(
        "{"
        "\"sensor_id\":\"%s\","
        "\"temperature\":%.2f,"
        "\"humidity\":%.2f,"
        "\"air_quality\":%.2f,"
        "\"noise\":%.2f,"
        "\"status\":\"%s\","
        "\"alert_count\":%d"
        "}\n",
        reading.sensor_id,
        reading.temperature,
        reading.humidity,
        reading.air_quality,
        reading.noise,
        state_to_string(evaluation.state),
        evaluation.alert_count
    );

    return 0;
}