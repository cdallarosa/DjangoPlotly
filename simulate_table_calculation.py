import os
import django
import pandas as pd

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import Report, SampleMetadata, PeakResults, SystemInformation

result_id = 115173
main_peak_rt = 9.756  # Assuming this is the main peak RT
low_mw_cutoff = 15.0  # Typical value
peak_detection_mode = 'Peak Height'  # or 'RT'

sample = SampleMetadata.objects.filter(result_id=result_id).first()
system = SystemInformation.objects.filter(system_name=sample.system_name).first()
channel_name = system.channel_1

print(f"Sample: {sample.sample_name}")
print(f"System: {sample.system_name}")
print(f"Channel: {channel_name}")
print(f"Injection Volume: {sample.injection_volume}")
print("\n" + "=" * 80)

# Get peak results the same way the code does
peak_results = PeakResults.objects.filter(
    result_id=sample.result_id,
    channel_name=channel_name,
    system_name=sample.system_name
)

df = pd.DataFrame.from_records(peak_results.values())
print(f"\nDataFrame shape: {df.shape}")
print(f"\nDataFrame columns: {df.columns.tolist()}")

df['peak_retention_time'] = pd.to_numeric(df['peak_retention_time'], errors='coerce')
df = df.dropna(subset=['peak_retention_time'])
df['area'] = df['area'].astype(float)
df['peak_start_time'] = df['peak_start_time'].astype(float)
df['peak_end_time'] = df['peak_end_time'].astype(float)
df['height'] = df['height'].astype(float)

print(f"\nPeaks after conversion:")
print(df[['peak_retention_time', 'area', 'height', 'peak_start_time', 'peak_end_time']])

# Find main peak by height
if peak_detection_mode == 'Peak Height':
    main_peak_index = df['height'].idxmax()
    main_peak_row = df.loc[main_peak_index]
    actual_peak_rt = main_peak_row['peak_retention_time']
    print(f"\n*** Main peak found by HEIGHT ***")
else:
    main_peak_index = (df['peak_retention_time'] - main_peak_rt).abs().idxmin()
    main_peak_row = df.loc[main_peak_index]
    actual_peak_rt = main_peak_rt
    print(f"\n*** Main peak found by RT ***")

print(f"Main peak index: {main_peak_index}")
print(f"Main peak RT: {main_peak_row['peak_retention_time']}")
print(f"Main peak area: {main_peak_row['area']}")
print(f"Main peak height: {main_peak_row['height']}")

main_peak_area = round(main_peak_row['area'], 2)
main_peak_start = main_peak_row['peak_start_time']
main_peak_end = main_peak_row['peak_end_time']

# Exclude the main peak
df_excluding_main_peak = df.drop(index=main_peak_index)

# Calculate HMW and LMW
hmw_area = round(
    df_excluding_main_peak[df_excluding_main_peak['peak_retention_time'] < actual_peak_rt]['area'].sum(), 2
)
lmw_area = round(
    df_excluding_main_peak[
        (df_excluding_main_peak['peak_retention_time'] > actual_peak_rt) &
        (df_excluding_main_peak['peak_retention_time'] <= low_mw_cutoff)
    ]['area'].sum(), 2
)

total_area = main_peak_area + hmw_area + lmw_area

print(f"\n" + "=" * 80)
print("CALCULATED VALUES:")
print("=" * 80)
print(f"Main Peak Area: {main_peak_area}")
print(f"HMW Area: {hmw_area}")
print(f"LMW Area: {lmw_area}")
print(f"Total Area: {total_area}")
print(f"\nMain Peak %: {round((main_peak_area / total_area) * 100, 2) if total_area > 0 else 0}")
print(f"HMW %: {round((hmw_area / total_area) * 100, 2) if total_area > 0 else 0}")
print(f"LMW %: {round((lmw_area / total_area) * 100, 2) if total_area > 0 else 0}")

print(f"\n" + "=" * 80)
print("PEAKS CONTRIBUTING TO EACH REGION:")
print("=" * 80)
print(f"\nHMW peaks (RT < {actual_peak_rt}):")
hmw_peaks = df_excluding_main_peak[df_excluding_main_peak['peak_retention_time'] < actual_peak_rt]
print(hmw_peaks[['peak_retention_time', 'area']])

print(f"\nMain Peak (index {main_peak_index}):")
print(f"  RT: {main_peak_row['peak_retention_time']}, Area: {main_peak_row['area']}")

print(f"\nLMW peaks ({actual_peak_rt} < RT <= {low_mw_cutoff}):")
lmw_peaks = df_excluding_main_peak[
    (df_excluding_main_peak['peak_retention_time'] > actual_peak_rt) &
    (df_excluding_main_peak['peak_retention_time'] <= low_mw_cutoff)
]
print(lmw_peaks[['peak_retention_time', 'area']])
