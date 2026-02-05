import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from apps.dsp.akta.models import AktaResult, AktaChromatogram, AktaFraction, AktaPhase

# Get result
result = AktaResult.objects.get(result_id='40')
print(f'Result ID: {result.result_id}')
print(f'Result Name: {result.result_name}')
print(f'System: {result.system_name}')
print()

# Find UV peak location
print('=== UV PEAK LOCATION (Top 10 highest UV values) ===')
chrom_data = AktaChromatogram.objects.filter(result=result).order_by('-uv_1_280')[:10]
for c in chrom_data:
    print(f'  ml={c.ml:.3f}, UV280={c.uv_1_280:.4f} AU')
print()

# Get a range of chromatogram data around the peak
peak_ml = chrom_data[0].ml
print(f'=== CHROMATOGRAM DATA AROUND PEAK (ml ~{peak_ml:.1f}) ===')
chrom_range = AktaChromatogram.objects.filter(
    result=result,
    ml__gte=peak_ml - 5,
    ml__lte=peak_ml + 5
).order_by('ml')[::10]  # Every 10th point
for c in chrom_range:
    print(f'  ml={c.ml:.3f}, UV280={c.uv_1_280:.4f} AU')
print()

# Get fraction events for 3.A (peak region), 3.B and 3.C
print('=== FRACTION EVENTS (3.A, 3.B, 3.C series) ===')
for series in ['3.A.', '3.B.', '3.C.']:
    fractions = list(AktaFraction.objects.filter(
        result=result,
        fraction__contains=series
    ).order_by('ml')[:8])
    if fractions:
        print(f'  {series[:-1]} series:')
        for f in fractions:
            print(f'    {f.fraction}: ml={f.ml:.3f}')
print()

# Get phases
print('=== PHASES ===')
phases = AktaPhase.objects.filter(result=result).order_by('order_num')
for p in phases:
    print(f'  {p.name}: start={p.start_ml:.3f}, end={p.end_ml:.3f}')
print()

# Check if there's an offset issue
if phases:
    sample_app = phases.filter(name='Sample Application').first()
    if sample_app:
        print(f'=== OFFSET ANALYSIS ===')
        print(f'Sample Application starts at: {sample_app.start_ml:.3f} mL')
        print(f'UV Peak is at: {peak_ml:.3f} mL')
        print(f'Offset if zeroing at Sample Application: {sample_app.start_ml:.3f} mL')
        print(f'Peak would appear at: {peak_ml - sample_app.start_ml:.3f} mL (after offset)')
        print()

        # Check first few fractions
        first_fraction = AktaFraction.objects.filter(result=result, fraction__contains='3.A.').order_by('ml').first()
        if first_fraction:
            print(f'First 3.A fraction at: {first_fraction.ml:.3f} mL (raw)')
            print(f'First 3.A fraction would appear at: {first_fraction.ml - sample_app.start_ml:.3f} mL (after offset)')
