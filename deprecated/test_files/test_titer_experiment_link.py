import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import LimsTiterResult, LimsSampleAnalysis, USPExperiment, USPVessel, USPSeedTrain, USPProcessStep

print("=" * 80)
print("TESTING TITER DATA LINKING TO USP EXPERIMENTS")
print("=" * 80)

# Get all USP experiments
experiments = USPExperiment.objects.all()
print(f"\nFound {experiments.count()} USP Experiments")

for exp in experiments:
    print(f"\nExperiment: {exp.experiment_id} - {exp.experiment_name}")

    # Get process steps
    process_steps = USPProcessStep.objects.filter(experiment=exp)
    print(f"   Process Steps: {process_steps.count()}")

    for step in process_steps:
        print(f"   Step {step.step_order}: {step.step_name} ({step.step_type})")

        # Get vessels
        vessels = USPVessel.objects.filter(process_step=step)
        seed_trains = USPSeedTrain.objects.filter(process_step=step)

        all_vessel_ids = list(vessels.values_list('vessel_id', flat=True)) + list(seed_trains.values_list('seed_train_id', flat=True))

        print(f"      Vessels: {all_vessel_ids}")

        # Check if there are titer results for these vessels
        for vessel_id in all_vessel_ids:
            # Look for samples that contain this vessel ID
            samples = LimsSampleAnalysis.objects.filter(sample_id__icontains=vessel_id)

            titer_count = 0
            sample_examples = []
            for sample in samples[:5]:  # Show first 5
                try:
                    titer = LimsTiterResult.objects.get(sample_id=sample.sample_id)
                    titer_count += 1
                    sample_examples.append(f"{sample.sample_id} (Titer: {titer.titer})")
                except LimsTiterResult.DoesNotExist:
                    pass

            total_samples = samples.count()
            if total_samples > 0:
                print(f"      {vessel_id}: {total_samples} samples, {titer_count} with titer data")
                if sample_examples:
                    print(f"         Examples: {', '.join(sample_examples[:3])}")

print("\n" + "=" * 80)
print("CHECKING ALL TITER SAMPLES FOR PATTERN MATCHING")
print("=" * 80)

# Get all titer results with UP pattern
all_titer = LimsTiterResult.objects.select_related('sample_id').filter(
    sample_id__sample_id__istartswith='UP'
)[:50]

print(f"\nFound {all_titer.count()} titer results starting with 'UP'\n")

import re
def parse_vessel_id(sample_id):
    """Extract vessel ID like UPFB0001 or UPST0001 from sample"""
    match = re.search(r'(UPFB\d+|UPST\d+)', sample_id, re.IGNORECASE)
    return match.group(1).upper() if match else None

# Group by vessel ID
from collections import defaultdict
vessel_titer_map = defaultdict(list)

for result in all_titer:
    sample_id = result.sample_id.sample_id
    vessel_id = parse_vessel_id(sample_id)

    if vessel_id:
        vessel_titer_map[vessel_id].append({
            'sample_id': sample_id,
            'titer': result.titer,
            'date': result.sample_id.sample_date
        })

print(f"Grouped into {len(vessel_titer_map)} unique vessels:\n")
for vessel_id, samples in sorted(vessel_titer_map.items()):
    print(f"  {vessel_id}: {len(samples)} samples")
    for sample in samples[:3]:  # Show first 3
        print(f"    - {sample['sample_id']}: Titer={sample['titer']} g/L, Date={sample['date']}")
    if len(samples) > 3:
        print(f"    ... and {len(samples) - 3} more")