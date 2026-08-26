from app import create_app
from app.db import insert_reading
from app.detector import evaluate_reading
from app.simulator import generate_reading

create_app()
for i in range(12):
    reading = generate_reading(i)
    reading.update(evaluate_reading(reading))
    insert_reading(reading)
print("Inserted 12 simulated sensor readings.")
