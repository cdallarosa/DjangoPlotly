import xml.etree.ElementTree as ET

frd_file = "plotly_integration/process_development/analytical/octet/data/20250917 PE P5216 - 5377 plate 2 kappa 50 ugl/250917_001.frd"

tree = ET.parse(frd_file)
root = tree.getroot()

exp_info = root.find('ExperimentInfo')
print(f'Sensor: {exp_info.findtext("SensorName")}')
print(f'Plate: {exp_info.findtext("PlateName")}')

steps = root.findall('.//KineticsData/Step')
print(f'\nTotal steps: {len(steps)}\n')

for i, step in enumerate(steps):
    common = step.find('CommonData')
    print(f'Step {i+1}: {step.findtext("StepName")}')
    print(f'  Type: {step.findtext("StepType")}')
    print(f'  Sample: {common.findtext("SampleID")}')
    print(f'  Well Type: {common.findtext("WellType")}')
    print(f'  Location: {common.findtext("SampleLocation")}')
    print(f'  Row: {common.findtext("SampleRow")}')
    print(f'  Time: {common.findtext("AssayTime")}s')
    print()
