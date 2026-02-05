"""
Test plot generation
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from analytical.utils.sec_plotting import analyze_samples, create_sec_plot

print("Testing SEC plot generation...")
print("=" * 60)

# Test with report 683
result_ids = ['89996', '89948', '89997']

print(f"\n1. Analyzing {len(result_ids)} samples...")
analysis_data = analyze_samples(
    result_ids=result_ids,
    peak_mode='rt',
    main_peak_rt=10.5,
    low_mw_cutoff=12,
    use_std_curve=False
)

print(f"   Time series fetched: {len(analysis_data['time_series'])} samples")
print(f"   Metadata fetched: {len(analysis_data['metadata'])} samples")
print(f"   Analysis results: {len(analysis_data['analysis_results'])} samples")

print("\n2. Time series data check:")
for rid, df in analysis_data['time_series'].items():
    print(f"   {rid}: {len(df)} data points, columns: {list(df.columns)}")

print("\n3. Creating plot...")
try:
    plot_json = create_sec_plot(
        time_series_dict=analysis_data['time_series'],
        metadata_dict=analysis_data['metadata'],
        analysis_results=analysis_data['analysis_results'],
        show_uv280=True,
        show_uv260=False,
        show_pressure=False
    )

    print(f"   [OK] Plot JSON generated: {len(plot_json)} characters")

    # Try to parse it back
    import json
    plot_data = json.loads(plot_json)
    print(f"   [OK] Plot has {len(plot_data.get('data', []))} traces")
    print(f"   [OK] Layout title: {plot_data.get('layout', {}).get('title', {}).get('text', 'N/A')}")

    # Check first trace
    if plot_data.get('data'):
        first_trace = plot_data['data'][0]
        print(f"   [OK] First trace: {first_trace.get('name', 'N/A')}, {len(first_trace.get('x', []))} points")

    print("\n" + "=" * 60)
    print("SUCCESS: Plot generation working correctly!")
    print("=" * 60)

except Exception as e:
    print(f"   [ERROR] Failed to create plot: {e}")
    import traceback
    traceback.print_exc()
