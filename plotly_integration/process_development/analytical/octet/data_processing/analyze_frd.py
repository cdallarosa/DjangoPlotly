import xml.etree.ElementTree as ET
import sys

frd_file = sys.argv[1] if len(sys.argv) > 1 else "plotly_integration/process_development/analytical/octet/data/20250917 PE P5216 - 5377 plate 2 kappa 50 ugl/250917_001.frd"

tree = ET.parse(frd_file)
root = tree.getroot()

exp_info = root.find('ExperimentInfo')
print('Sensor:', exp_info.findtext('SensorName'))

steps = root.findall('.//KineticsData/Step')
print(f'\nTotal steps: {len(steps)}')

for i, step in enumerate(steps[:8]):
    common = step.find('CommonData')
    print(f'\nStep {i+1}:')
    print(f'  Name: {step.findtext("StepName")}')
    print(f'  Type: {step.findtext("StepType")}')
    print(f'  Sample: {common.findtext("SampleID")}')
    print(f'  Location: {common.findtext("SampleLocation")}')
    print(f'  Conc: {common.findtext("Concentration")} {common.findtext("ConcentrationUnits")}')
