"""
Verify Octet data import
"""
import os
import sys
import django

# Setup Django - navigate to project root
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../../..'))
sys.path.insert(0, project_root)
os.chdir(project_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import (
    OctetExperiment, OctetSensorData, OctetStepData,
    OctetTimeSeriesData, OctetSensorLayout, OctetSampleLayout
)

print("=" * 70)
print("OCTET DATA VERIFICATION")
print("=" * 70)

# Get the experiment
exp = OctetExperiment.objects.get(id=1)

print(f"\nExperiment Details:")
print(f"  Name: {exp.experiment_name}")
print(f"  Type: {exp.experiment_type} - {exp.experiment_subtype}")
print(f"  Run ID: {exp.run_id}")
print(f"  Date: {exp.start_datetime}")
print(f"  Temperature: {exp.temperature}°C")
print(f"  Imported by: {exp.imported_by}")

print(f"\nRecord Counts:")
print(f"  Sensors: {exp.sensors.count()}")
print(f"  Sensor Layout: {exp.sensor_layout.count()}")
print(f"  Sample Layout: {exp.sample_layout.count()}")
print(f"  Step Sequence: {exp.step_sequence.count()}")

# Count steps
total_steps = 0
for sensor in exp.sensors.all():
    total_steps += sensor.steps.count()
print(f"  Total Steps: {total_steps}")

# Count time series (sample a few sensors)
print(f"\nTime Series Counts (sampling):")
for i, sensor in enumerate(exp.sensors.all()[:3], 1):
    ts_count = 0
    for step in sensor.steps.all():
        ts_count += step.time_series.count()
    print(f"  Sensor {sensor.sensor_location}: {ts_count} points")

print(f"\nSensor Data (First 5 sensors):")
print(f"  {'Location':<10} {'Sample ID':<30} {'Response (nm)':<15} {'Concentration'}")
print(f"  {'-'*10} {'-'*30} {'-'*15} {'-'*15}")
for sensor in exp.sensors.all()[:5]:
    response_str = f"{sensor.response:.4f}" if sensor.response else "N/A"
    conc_str = f"{sensor.concentration}" if sensor.concentration else "N/A"
    print(f"  {sensor.sensor_location:<10} {sensor.sample_id[:30]:<30} {response_str:<15} {conc_str}")

print(f"\nStep Sequence:")
for step_seq in exp.step_sequence.all():
    print(f"  {step_seq.step_order}. {step_seq.step_name:<20} ({step_seq.assay_time}s @ {step_seq.flow_rate} RPM)")

# Sample time series data for one sensor
print(f"\nTime Series Sample (Sensor A1, Association Step):")
sensor_a1 = exp.sensors.get(sensor_location='A1')
assoc_step = sensor_a1.steps.filter(step_name__icontains='Association').first()

if assoc_step:
    ts_count = assoc_step.time_series.count()
    print(f"  Step: {assoc_step.step_name}")
    print(f"  Total points: {ts_count}")
    print(f"  Start time: {assoc_step.start_time}s")
    print(f"  Duration: {assoc_step.assay_time}s")

    # Show first 5 points
    print(f"\n  First 5 time points:")
    print(f"    {'Time (s)':<12} {'Response (nm)'}")
    print(f"    {'-'*12} {'-'*15}")
    for ts in assoc_step.time_series.all()[:5]:
        print(f"    {ts.time:<12.2f} {ts.response:.4f}")

    # Show last 5 points
    print(f"\n  Last 5 time points:")
    print(f"    {'Time (s)':<12} {'Response (nm)'}")
    print(f"    {'-'*12} {'-'*15}")
    for ts in assoc_step.time_series.all()[ts_count-5:]:
        print(f"    {ts.time:<12.2f} {ts.response:.4f}")

print("\n" + "=" * 70)
print("VERIFICATION COMPLETE")
print("=" * 70)
print(f"\nAdmin URL: http://localhost:8000/admin/plotly_integration/octetexperiment/{exp.id}/")
