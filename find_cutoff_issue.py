import os
import django
import pandas as pd

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import SampleMetadata, PeakResults, SystemInformation

result_id = 115173

sample = SampleMetadata.objects.filter(result_id=result_id).first()
system = SystemInformation.objects.filter(system_name=sample.system_name).first()
channel_name = system.channel_1

peak_results = PeakResults.objects.filter(
    result_id=sample.result_id,
    channel_name=channel_name,
    system_name=sample.system_name
)

df = pd.DataFrame.from_records(peak_results.values())
df['peak_retention_time'] = pd.to_numeric(df['peak_retention_time'], errors='coerce')
df = df.dropna(subset=['peak_retention_time'])
df['area'] = df['area'].astype(float)
df['peak_start_time'] = df['peak_start_time'].astype(float)
df['peak_end_time'] = df['peak_end_time'].astype(float)
df['height'] = df['height'].astype(float)

# Find main peak by height
main_peak_index = df['height'].idxmax()
main_peak_row = df.loc[main_peak_index]
actual_peak_rt = main_peak_row['peak_retention_time']

main_peak_area = round(main_peak_row['area'], 2)
main_peak_start = main_peak_row['peak_start_time']
main_peak_end = main_peak_row['peak_end_time']

df_excluding_main_peak = df.drop(index=main_peak_index)

# Calculate HMW
hmw_area = round(
    df_excluding_main_peak[df_excluding_main_peak['peak_retention_time'] < actual_peak_rt]['area'].sum(), 2
)

print("TESTING DIFFERENT low_mw_cutoff VALUES:")
print("=" * 80)

# Test what cutoff gives us 89.62%
target_percent = 89.62

for cutoff in [10.033, 13.0, 13.133, 13.2, 13.372, 14.0, 14.053, 15.0, 20.0]:
    lmw_area = round(
        df_excluding_main_peak[
            (df_excluding_main_peak['peak_retention_time'] > actual_peak_rt) &
            (df_excluding_main_peak['peak_retention_time'] <= cutoff)
        ]['area'].sum(), 2
    )

    total_area = main_peak_area + hmw_area + lmw_area
    main_peak_percent = round((main_peak_area / total_area) * 100, 2) if total_area > 0 else 0

    marker = " <-- MATCHES 89.62%" if abs(main_peak_percent - target_percent) < 0.01 else ""

    print(f"Cutoff: {cutoff:7.3f} | LMW Area: {lmw_area:8.0f} | Total Area: {total_area:9.0f} | Main Peak %: {main_peak_percent:6.2f}{marker}")

print("\n" + "=" * 80)
print("KEY VALUES FROM PEAKS:")
print("=" * 80)
print(f"Main peak end time: {main_peak_end}")
print(f"Peak at RT 10.109 end time: {df[df['peak_retention_time'] == 10.109]['peak_end_time'].values[0]}")
print(f"Peak at RT 13.372 retention time: 13.372")
print(f"Peak at RT 14.053 retention time: 14.053")

print("\n" + "=" * 80)
print("CONCLUSION:")
print("=" * 80)
print("If Main Peak % = 89.62%, then low_mw_cutoff is set to approximately 13.133")
print("This excludes peaks at RT 13.372 (area 1,064) and RT 14.053 (area 1,706)")
print("The correct cutoff should be >= 14.053 to include all LMW peaks")
