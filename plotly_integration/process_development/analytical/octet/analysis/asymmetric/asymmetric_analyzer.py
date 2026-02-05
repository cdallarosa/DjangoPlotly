"""
Asymmetric Analyzer - ProA/Kappa Quantification

Analyzes asymmetric antibodies by measuring ProA loading and Kappa concentration
using linear slope analysis over specified time windows.
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, Any, List
import logging

from ..base_analyzer import BaseOctetAnalyzer
from plotly_integration.models import OctetTimeSeriesData


class AsymmetricAnalyzer(BaseOctetAnalyzer):
    """
    Asymmetric Analysis for ProA/Kappa quantification.

    This analyzer:
    1. Calculates ProA loading slope in a specified time window
    2. Calculates Kappa concentration slope in another time window
    3. Optionally generates standard curves from designated standard samples
    4. Calculates concentrations for unknown samples based on standard curves

    Typical workflow:
    - ProA Loading: Measures how much antibody loaded onto ProA sensor (e.g., 420-430s)
    - Kappa Concentration: Measures kappa light chain concentration (e.g., 520-530s)
    """

    # Required properties from BaseOctetAnalyzer
    name = "Asymmetric Analysis"
    analysis_type_key = "ASYMMETRIC"
    required_steps = []  # Can work with any step configuration
    description = "ProA/Kappa quantification using slope analysis for asymmetric antibodies"

    def get_default_parameters(self) -> Dict[str, Any]:
        """Return default analysis parameters with step-based selection"""
        return {
            # Baseline correction - step-based
            'baseline_step': 1,
            'baseline_start_offset': 0.0,
            'baseline_end_offset': 10.0,
            'use_baseline_correction': True,

            # ProA analysis - step-based
            'proa_step': None,  # Will be auto-detected or set by user
            'proa_start_offset': 0.0,
            'proa_end_offset': 10.0,

            # Kappa analysis - step-based
            'kappa_step': None,  # Will be auto-detected or set by user
            'kappa_start_offset': 0.0,
            'kappa_end_offset': 10.0,

            # %BB analysis - step-based
            'bb_step': None,  # Will be auto-detected or set by user
            'bb_time1_offset': 0.0,
            'bb_time2_offset': 10.0,

            # Buffer sample identification
            'buffer_keywords': ['buffer', 'blank', 'ref', 'reference'],
            'use_buffer_subtraction': True,

            # Standard curve generation
            'use_standard_curve': True,
            'min_standards_required': 3,

            # Quality thresholds
            'min_r_squared': 0.95,  # Minimum R² for slope fit
            'min_data_points': 3,    # Minimum points in time window
        }

    def get_parameter_schema(self) -> List[Dict]:
        """Return UI schema for parameters with step-based selection"""
        # Get step options if experiment is available
        step_options = []
        if self.experiment:
            from plotly_integration.models import OctetStepData
            # Get unique steps for this experiment
            steps = OctetStepData.objects.filter(
                sensor__experiment=self.experiment
            ).values('step_number', 'step_name').distinct().order_by('step_number')

            step_options = [
                {'label': f"Step {step['step_number']}: {step['step_name']}", 'value': step['step_number']}
                for step in steps
            ]

        return [
            {
                'section': 'Baseline Correction',
                'parameters': [
                    {
                        'id': 'use_baseline_correction',
                        'label': 'Enable Baseline Normalization',
                        'type': 'checkbox',
                        'default': True,
                        'help_text': 'Step 1: Normalize to initial baseline'
                    },
                    {
                        'id': 'baseline_step',
                        'label': 'Baseline Step',
                        'type': 'dropdown',
                        'options': step_options,
                        'default': 1 if step_options else None,
                        'help_text': 'Select step for baseline correction'
                    },
                    {
                        'id': 'baseline_start_offset',
                        'label': 'Start Offset',
                        'type': 'numeric',
                        'default': 0.0,
                        'min': 0,
                        'step': 1,
                        'unit': 's',
                        'help_text': 'Offset from step start (seconds)'
                    },
                    {
                        'id': 'baseline_end_offset',
                        'label': 'End Offset',
                        'type': 'numeric',
                        'default': 10.0,
                        'min': 0,
                        'step': 1,
                        'unit': 's',
                        'help_text': 'Offset from step start (seconds)'
                    },
                    {
                        'id': 'use_buffer_subtraction',
                        'label': 'Enable Buffer Subtraction',
                        'type': 'checkbox',
                        'default': True,
                        'help_text': 'Step 2: Subtract buffer/reference samples (auto-detected)'
                    }
                ]
            },
            {
                'section': 'ProA Loading Analysis',
                'parameters': [
                    {
                        'id': 'proa_step',
                        'label': 'Analysis Step',
                        'type': 'dropdown',
                        'options': step_options,
                        'default': step_options[0]['value'] if step_options else None,
                        'help_text': 'Select step for ProA analysis'
                    },
                    {
                        'id': 'proa_start_offset',
                        'label': 'Start Offset',
                        'type': 'numeric',
                        'default': 0.0,
                        'min': 0,
                        'step': 1,
                        'unit': 's',
                        'help_text': 'Offset from step start for ProA slope calculation'
                    },
                    {
                        'id': 'proa_end_offset',
                        'label': 'End Offset',
                        'type': 'numeric',
                        'default': 10.0,
                        'min': 0,
                        'step': 1,
                        'unit': 's',
                        'help_text': 'Offset from step start for ProA slope calculation'
                    }
                ]
            },
            {
                'section': '%BB Analysis',
                'parameters': [
                    {
                        'id': 'bb_step',
                        'label': 'Analysis Step',
                        'type': 'dropdown',
                        'options': step_options,
                        'default': step_options[0]['value'] if step_options else None,
                        'help_text': 'Select step for %BB calculation'
                    },
                    {
                        'id': 'bb_time1_offset',
                        'label': 'Time Point 1 Offset',
                        'type': 'numeric',
                        'default': 0.0,
                        'min': 0,
                        'step': 1,
                        'unit': 's',
                        'help_text': 'First time point offset from step start'
                    },
                    {
                        'id': 'bb_time2_offset',
                        'label': 'Time Point 2 Offset',
                        'type': 'numeric',
                        'default': 10.0,
                        'min': 0,
                        'step': 1,
                        'unit': 's',
                        'help_text': 'Second time point offset from step start'
                    }
                ]
            },
            {
                'section': 'Kappa Concentration Analysis',
                'parameters': [
                    {
                        'id': 'kappa_step',
                        'label': 'Analysis Step',
                        'type': 'dropdown',
                        'options': step_options,
                        'default': step_options[0]['value'] if step_options else None,
                        'help_text': 'Select step for Kappa analysis'
                    },
                    {
                        'id': 'kappa_start_offset',
                        'label': 'Start Offset',
                        'type': 'numeric',
                        'default': 0.0,
                        'min': 0,
                        'step': 1,
                        'unit': 's',
                        'help_text': 'Offset from step start for Kappa slope calculation'
                    },
                    {
                        'id': 'kappa_end_offset',
                        'label': 'End Offset',
                        'type': 'numeric',
                        'default': 10.0,
                        'min': 0,
                        'step': 1,
                        'unit': 's',
                        'help_text': 'Offset from step start for Kappa slope calculation'
                    }
                ]
            },
            {
                'section': 'Standard Curve Options',
                'parameters': [
                    {
                        'id': 'use_standard_curve',
                        'label': 'Generate Standard Curves',
                        'type': 'checkbox',
                        'default': True,
                        'help_text': 'Create standard curves from standards (requires concentration metadata)'
                    },
                    {
                        'id': 'min_standards_required',
                        'label': 'Minimum Standards',
                        'type': 'numeric',
                        'default': 3,
                        'min': 2,
                        'max': 10,
                        'step': 1,
                        'help_text': 'Minimum number of standards needed for curve fitting'
                    }
                ]
            },
            {
                'section': 'Quality Control',
                'parameters': [
                    {
                        'id': 'min_r_squared',
                        'label': 'Minimum R²',
                        'type': 'numeric',
                        'default': 0.95,
                        'min': 0,
                        'max': 1,
                        'step': 0.01,
                        'help_text': 'Minimum R² value for accepting slope fits'
                    },
                    {
                        'id': 'min_data_points',
                        'label': 'Minimum Data Points',
                        'type': 'numeric',
                        'default': 3,
                        'min': 2,
                        'max': 100,
                        'step': 1,
                        'help_text': 'Minimum data points required in analysis window'
                    }
                ]
            }
        ]

    def validate_data(self) -> tuple:
        """Validate that experiment has suitable data"""
        if not self.experiment:
            return False, "No experiment provided"

        if not self.sensors:
            return False, "No sensors found in experiment"

        # Check if we have time series data
        sample_sensor = self.sensors[0]
        time_series_count = OctetTimeSeriesData.objects.filter(
            run_id=self.experiment.run_id,
            sensor_location=sample_sensor.sensor_location
        ).count()

        if time_series_count == 0:
            return False, "No time series data found for experiment"

        return True, "Data validation passed"

    def _resolve_step_time(self, step_number, offset_seconds):
        """
        Resolve step number + offset to absolute time

        Args:
            step_number: The step number (e.g., 1, 2, 3...)
            offset_seconds: Offset in seconds from the step start

        Returns:
            Absolute time in seconds, or None if step not found
        """
        if not self.experiment or not self.sensors or step_number is None:
            return None

        # Get time series data for the first sensor to find step timing
        reference_sensor = self.sensors[0]

        # Query for the step's time range
        step_times = OctetTimeSeriesData.objects.filter(
            run_id=self.experiment.run_id,
            sensor_location=reference_sensor.sensor_location,
            step_number=step_number
        ).order_by('time').values_list('time', flat=True)

        if not step_times:
            logging.warning(f"No time data found for step {step_number}")
            return None

        # Step start time is the first time point in the step
        step_start_time = step_times[0]

        # Calculate absolute time
        absolute_time = step_start_time + offset_seconds

        logging.debug(f"Resolved step {step_number} + {offset_seconds}s offset = {absolute_time}s absolute")

        return absolute_time

    def _get_step_time_range(self, step_number):
        """
        Get the start and end time for a given step

        Args:
            step_number: The step number

        Returns:
            Tuple of (start_time, end_time) or (None, None) if step not found
        """
        if not self.experiment or not self.sensors or step_number is None:
            return None, None

        # Get time series data for the first sensor to find step timing
        reference_sensor = self.sensors[0]

        # Query for the step's time range
        step_times = OctetTimeSeriesData.objects.filter(
            run_id=self.experiment.run_id,
            sensor_location=reference_sensor.sensor_location,
            step_number=step_number
        ).order_by('time').values_list('time', flat=True)

        if not step_times:
            return None, None

        return step_times[0], step_times[len(step_times)-1]

    def analyze(self) -> Dict[str, Any]:
        """Perform asymmetric analysis with two-step baseline correction and %BB"""
        print(f"\n{'='*80}")
        print(f"ASYMMETRIC ANALYSIS: Starting analysis for experiment {self.experiment.experiment_name}")
        print(f"{'='*80}")

        # Extract step-based parameters and resolve to absolute times
        # Baseline correction
        baseline_step = self.parameters.get('baseline_step', 1)
        baseline_start_offset = float(self.parameters.get('baseline_start_offset', 0.0))
        baseline_end_offset = float(self.parameters.get('baseline_end_offset', 10.0))

        # ProA analysis
        proa_step = self.parameters.get('proa_step')
        proa_start_offset = float(self.parameters.get('proa_start_offset', 0.0))
        proa_end_offset = float(self.parameters.get('proa_end_offset', 10.0))

        # Kappa analysis
        kappa_step = self.parameters.get('kappa_step')
        kappa_start_offset = float(self.parameters.get('kappa_start_offset', 0.0))
        kappa_end_offset = float(self.parameters.get('kappa_end_offset', 10.0))

        # %BB analysis
        bb_step = self.parameters.get('bb_step')
        bb_time1_offset = float(self.parameters.get('bb_time1_offset', 0.0))
        bb_time2_offset = float(self.parameters.get('bb_time2_offset', 10.0))

        # Resolve to absolute times
        baseline_start = self._resolve_step_time(baseline_step, baseline_start_offset)
        baseline_end = self._resolve_step_time(baseline_step, baseline_end_offset)

        proa_start = self._resolve_step_time(proa_step, proa_start_offset)
        proa_end = self._resolve_step_time(proa_step, proa_end_offset)

        kappa_start = self._resolve_step_time(kappa_step, kappa_start_offset)
        kappa_end = self._resolve_step_time(kappa_step, kappa_end_offset)

        bb_time1 = self._resolve_step_time(bb_step, bb_time1_offset)
        bb_time2 = self._resolve_step_time(bb_step, bb_time2_offset)

        # Other parameters
        use_std_curve = self.parameters['use_standard_curve']
        min_standards = int(self.parameters['min_standards_required'])

        print(f"PARAMETERS (Step-Based):")
        baseline_str = f"[{baseline_start:.1f}-{baseline_end:.1f}s]" if baseline_start is not None and baseline_end is not None else "[Not resolved]"
        proa_str = f"[{proa_start:.1f}-{proa_end:.1f}s]" if proa_start is not None and proa_end is not None else "[Not configured]"
        kappa_str = f"[{kappa_start:.1f}-{kappa_end:.1f}s]" if kappa_start is not None and kappa_end is not None else "[Not configured]"
        bb_str = f"[{bb_time1:.1f}s, {bb_time2:.1f}s]" if bb_time1 is not None and bb_time2 is not None else "[Not configured]"

        print(f"  Baseline: Step {baseline_step} + [{baseline_start_offset}-{baseline_end_offset}s] → {baseline_str}")
        print(f"  ProA: Step {proa_step} + [{proa_start_offset}-{proa_end_offset}s] → {proa_str}")
        print(f"  Kappa: Step {kappa_step} + [{kappa_start_offset}-{kappa_end_offset}s] → {kappa_str}")
        print(f"  %BB: Step {bb_step} + [{bb_time1_offset}s, {bb_time2_offset}s] → {bb_str}")
        print(f"  Baseline correction: Two-step (normalize + buffer subtract)")
        print(f"  Standard curves: {use_std_curve}")

        # Step 1: Identify buffer samples
        buffer_sensors = self._identify_buffer_samples()

        # Step 2: Calculate buffer baseline
        buffer_time, buffer_response = self._calculate_buffer_baseline(buffer_sensors)

        # Step 3: Identify and parse standards from sample names
        standard_info = self._identify_and_parse_standards()

        results = {
            'samples': [],
            'proa_standards': [],
            'kappa_standards': [],
            'proa_curve': None,
            'kappa_curve': None,
            'buffer_sensors': [s.sensor_location for s in buffer_sensors],
            'buffer_time': buffer_time,  # Store for plotting
            'buffer_response': buffer_response  # Store for plotting
        }

        # Analyze each sensor
        for sensor in self.sensors:
            print(f"\nAnalyzing sensor: {sensor.sensor_location} ({sensor.sample_id})")

            # Skip buffer sensors from analysis results
            if sensor in buffer_sensors:
                print(f"  [SKIP] Buffer sample - not included in results")
                continue

            # Get time series data for this sensor
            time_series = OctetTimeSeriesData.objects.filter(
                run_id=self.experiment.run_id,
                sensor_location=sensor.sensor_location
            ).order_by('time').values_list('time', 'response')

            if not time_series:
                print(f"  [WARN] No time series data for {sensor.sensor_location}")
                continue

            times, responses = zip(*time_series)
            time_data = np.array(times)
            response_data = np.array(responses)

            # Apply two-step baseline correction
            corrected_response = self._apply_two_step_baseline_correction(
                time_data, response_data, buffer_time, buffer_response
            )
            print(f"  Two-step baseline correction applied")

            # Calculate ProA slope
            proa_slope, proa_intercept, proa_r2 = self._calculate_slope(
                time_data, corrected_response, proa_start, proa_end
            )

            # Calculate Kappa slope
            kappa_slope, kappa_intercept, kappa_r2 = self._calculate_slope(
                time_data, corrected_response, kappa_start, kappa_end
            )

            # Calculate %BB
            bb_percentage, bb_resp1, bb_resp2 = self._calculate_bb_percentage(
                time_data, corrected_response, bb_time1, bb_time2
            )

            # Build result row
            result = {
                'sensor_location': sensor.sensor_location,
                'sample_id': sensor.sample_id,
                'concentration': sensor.concentration,
                'concentration_units': sensor.concentration_units,
                'proa_slope': proa_slope,
                'proa_r2': proa_r2,
                'kappa_slope': kappa_slope,
                'kappa_r2': kappa_r2,
                'bb_percentage': bb_percentage,
                'bb_resp1': bb_resp1,
                'bb_resp2': bb_resp2,
                'proa_concentration': None,  # Will be calculated from standard curve
                'kappa_concentration': None
            }

            results['samples'].append(result)

            if bb_percentage is not None:
                print(f"  %BB = {bb_percentage:.1f}%")

            # Check if this is a standard (from parsed name OR database concentration)
            is_standard = False
            std_concentration = None
            std_units = 'µg/mL'

            # Priority 1: Parsed from sample name (e.g., "STD 0.5")
            if sensor.sensor_location in standard_info:
                is_standard = True
                std_concentration = standard_info[sensor.sensor_location]['concentration']
                std_units = standard_info[sensor.sensor_location]['units']
            # Priority 2: Database concentration field
            elif sensor.concentration is not None and sensor.concentration > 0:
                is_standard = True
                std_concentration = sensor.concentration
                std_units = sensor.concentration_units or 'µg/mL'

            # If this is a standard, add to standards lists
            if use_std_curve and is_standard and std_concentration is not None:
                if proa_slope is not None:
                    results['proa_standards'].append({
                        'sensor': sensor.sensor_location,
                        'sample_id': sensor.sample_id,
                        'concentration': std_concentration,
                        'slope': proa_slope,
                        'r2': proa_r2
                    })
                    print(f"  [OK] Added to ProA standards: {std_concentration} {std_units}")

                if kappa_slope is not None:
                    results['kappa_standards'].append({
                        'sensor': sensor.sensor_location,
                        'sample_id': sensor.sample_id,
                        'concentration': std_concentration,
                        'slope': kappa_slope,
                        'r2': kappa_r2
                    })
                    print(f"  [OK] Added to Kappa standards: {std_concentration} {std_units}")

        # Generate standard curves if we have enough standards
        if use_std_curve:
            # ProA standard curve
            if len(results['proa_standards']) >= min_standards:
                print(f"\nGenerating ProA standard curve from {len(results['proa_standards'])} standards...")
                proa_curve = self._create_standard_curve(results['proa_standards'])
                results['proa_curve'] = proa_curve

                # Calculate concentrations for unknowns
                if proa_curve and proa_curve['slope'] is not None:
                    for sample in results['samples']:
                        if sample['proa_slope'] is not None:
                            conc = self._calculate_concentration(
                                sample['proa_slope'],
                                proa_curve['slope'],
                                proa_curve['intercept']
                            )
                            sample['proa_concentration'] = conc if conc > 0 else None
            else:
                print(f"\n[WARN] Insufficient ProA standards: {len(results['proa_standards'])} < {min_standards}")

            # Kappa standard curve
            if len(results['kappa_standards']) >= min_standards:
                print(f"\nGenerating Kappa standard curve from {len(results['kappa_standards'])} standards...")
                kappa_curve = self._create_standard_curve(results['kappa_standards'])
                results['kappa_curve'] = kappa_curve

                # Calculate concentrations for unknowns
                if kappa_curve and kappa_curve['slope'] is not None:
                    for sample in results['samples']:
                        if sample['kappa_slope'] is not None:
                            conc = self._calculate_concentration(
                                sample['kappa_slope'],
                                kappa_curve['slope'],
                                kappa_curve['intercept']
                            )
                            sample['kappa_concentration'] = conc if conc > 0 else None
            else:
                print(f"\n[WARN] Insufficient Kappa standards: {len(results['kappa_standards'])} < {min_standards}")

        self.results = results
        print(f"\n{'='*80}")
        print(f"ASYMMETRIC ANALYSIS: Complete - analyzed {len(results['samples'])} samples")
        print(f"{'='*80}\n")

        return results

    def _calculate_slope(self, time_data, response_data, start_time, end_time):
        """Calculate linear slope over time window using linear regression"""
        try:
            # Filter to time window
            mask = (time_data >= start_time) & (time_data <= end_time)

            if np.sum(mask) < self.parameters['min_data_points']:
                return None, None, None

            time_subset = time_data[mask]
            response_subset = response_data[mask]

            # Linear regression
            coeffs = np.polyfit(time_subset, response_subset, 1)
            slope = coeffs[0]  # nm/s
            intercept = coeffs[1]

            # Calculate R²
            fitted_values = np.polyval(coeffs, time_subset)
            ss_res = np.sum((response_subset - fitted_values) ** 2)
            ss_tot = np.sum((response_subset - np.mean(response_subset)) ** 2)
            r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

            # Check quality threshold
            if r_squared < self.parameters['min_r_squared']:
                logging.warning(f"Low R² value: {r_squared:.4f} < {self.parameters['min_r_squared']}")

            return slope, intercept, r_squared

        except Exception as e:
            logging.error(f"Error calculating slope: {e}")
            return None, None, None

    def _create_standard_curve(self, standards_data):
        """Create linear standard curve from standards"""
        if len(standards_data) < 2:
            return None

        concentrations = np.array([std['concentration'] for std in standards_data])
        slopes = np.array([std['slope'] for std in standards_data])

        # Linear fit: slope = m * concentration + b
        coeffs = np.polyfit(concentrations, slopes, 1)
        curve_slope = coeffs[0]
        curve_intercept = coeffs[1]

        # Calculate R²
        fitted_values = np.polyval(coeffs, concentrations)
        ss_res = np.sum((slopes - fitted_values) ** 2)
        ss_tot = np.sum((slopes - np.mean(slopes)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        print(f"  Standard curve: y = {curve_slope:.6f}x + {curve_intercept:.6f}, R² = {r_squared:.4f}")

        return {
            'slope': curve_slope,
            'intercept': curve_intercept,
            'r_squared': r_squared,
            'concentrations': concentrations.tolist(),
            'responses': slopes.tolist()
        }

    def _calculate_concentration(self, measured_slope, curve_slope, curve_intercept):
        """Calculate concentration from measured slope using standard curve"""
        # slope = curve_slope * concentration + curve_intercept
        # concentration = (slope - intercept) / slope
        if curve_slope == 0:
            return None

        concentration = (measured_slope - curve_intercept) / curve_slope
        return concentration

    def _identify_buffer_samples(self):
        """Identify buffer/reference samples from sample IDs"""
        buffer_keywords = self.parameters.get('buffer_keywords', ['buffer', 'blank', 'ref', 'reference'])
        buffer_sensors = []

        print(f"\n{'='*80}")
        print(f"BUFFER IDENTIFICATION: Searching for buffer samples...")
        print(f"Keywords: {buffer_keywords}")
        print(f"{'='*80}")

        for sensor in self.sensors:
            sample_id = str(sensor.sample_id).upper()

            # Check if any keyword is in the sample ID
            for keyword in buffer_keywords:
                if keyword.upper() in sample_id:
                    buffer_sensors.append(sensor)
                    print(f"  [FOUND] {sensor.sensor_location} - {sensor.sample_id} (matched '{keyword}')")
                    break

        print(f"\nTotal buffer samples found: {len(buffer_sensors)}")
        print(f"{'='*80}\n")

        return buffer_sensors

    def _identify_and_parse_standards(self):
        """
        Identify standard samples and parse concentration from sample ID
        Looks for patterns like: "STD 0.5", "Std 0.25", "Standard 1.0", etc.
        """
        import re

        print(f"\n{'='*80}")
        print(f"STANDARD IDENTIFICATION: Searching for standard samples...")
        print(f"{'='*80}")

        standard_info = {}

        for sensor in self.sensors:
            sample_id = str(sensor.sample_id)

            # Look for patterns: "STD 0.5", "Std 0.25", "Standard 1.0", etc.
            # Pattern matches: STD/Std/Standard followed by a number
            pattern = r'(?:STD|Std|Standard)\s+([0-9.]+)'
            match = re.search(pattern, sample_id, re.IGNORECASE)

            if match:
                concentration = float(match.group(1))
                standard_info[sensor.sensor_location] = {
                    'sensor': sensor,
                    'concentration': concentration,
                    'units': 'µg/mL'  # Assuming µg/mL
                }
                print(f"  [FOUND] {sensor.sensor_location} - {sensor.sample_id} → {concentration} µg/mL")

        print(f"\nTotal standards found: {len(standard_info)}")
        print(f"{'='*80}\n")

        return standard_info

    def _calculate_buffer_baseline(self, buffer_sensors):
        """Calculate average buffer response across all time points"""
        if not buffer_sensors:
            print("No buffer samples found - skipping buffer baseline calculation")
            return None, None

        print(f"\n{'='*80}")
        print(f"BUFFER BASELINE CALCULATION: Averaging {len(buffer_sensors)} buffer samples...")
        print(f"{'='*80}")

        buffer_responses = []
        time_points = None

        for sensor in buffer_sensors:
            # Get time series data
            time_series = OctetTimeSeriesData.objects.filter(
                run_id=self.experiment.run_id,
                sensor_location=sensor.sensor_location
            ).order_by('time').values_list('time', 'response')

            if not time_series:
                print(f"  [WARN] No time series data for buffer {sensor.sensor_location}")
                continue

            times, responses = zip(*time_series)
            time_data = np.array(times)
            response_data = np.array(responses)

            if time_points is None:
                time_points = time_data

            buffer_responses.append(response_data)
            print(f"  [OK] {sensor.sensor_location} - {len(time_data)} time points")

        if not buffer_responses:
            print("No valid buffer data found")
            print(f"{'='*80}\n")
            return None, None

        # Calculate average buffer response at each time point
        avg_buffer_response = np.mean(buffer_responses, axis=0)

        print(f"\nBuffer baseline calculated:")
        print(f"  Time points: {len(time_points)}")
        print(f"  Avg response range: {avg_buffer_response.min():.4f} to {avg_buffer_response.max():.4f} nm")
        print(f"{'='*80}\n")

        return time_points, avg_buffer_response

    def _apply_two_step_baseline_correction(self, time_data, response_data, buffer_time=None, buffer_response=None):
        """
        Apply two-step baseline correction:
        Step 1: Normalize to initial baseline
        Step 2: Subtract interpolated buffer response (if available)
        """
        use_baseline = self.parameters.get('use_baseline_correction', True)
        use_buffer = self.parameters.get('use_buffer_subtraction', True)

        # Resolve baseline times from step-based parameters
        baseline_step = self.parameters.get('baseline_step', 1)
        baseline_start_offset = float(self.parameters.get('baseline_start_offset', 0.0))
        baseline_end_offset = float(self.parameters.get('baseline_end_offset', 10.0))

        baseline_start = self._resolve_step_time(baseline_step, baseline_start_offset)
        baseline_end = self._resolve_step_time(baseline_step, baseline_end_offset)

        # Fallback to 0 and 10 if resolution fails
        if baseline_start is None:
            baseline_start = 0.0
        if baseline_end is None:
            baseline_end = 10.0

        corrected_data = response_data.copy()

        # Step 1: Normalize to initial baseline
        if use_baseline:
            baseline_mask = (time_data >= baseline_start) & (time_data <= baseline_end)
            if np.sum(baseline_mask) > 0:
                baseline_value = np.mean(corrected_data[baseline_mask])
                corrected_data = corrected_data - baseline_value

        # Step 2: Subtract buffer response (if available and enabled)
        if use_buffer and buffer_time is not None and buffer_response is not None:
            try:
                from scipy.interpolate import interp1d

                # Create interpolation function for buffer
                buffer_interp = interp1d(
                    buffer_time,
                    buffer_response,
                    kind='linear',
                    bounds_error=False,
                    fill_value='extrapolate'
                )

                # Get buffer values at sensor time points
                buffer_at_sensor_times = buffer_interp(time_data)

                # Subtract buffer response
                corrected_data = corrected_data - buffer_at_sensor_times

            except Exception as e:
                logging.error(f"Error in buffer subtraction: {e}")

        return corrected_data

    def _calculate_bb_percentage(self, time_data, response_data, time1, time2):
        """
        Calculate %BB (percentage of binding blocked)
        Formula: (1 - value2/value1 - 0.1) * 100
        """
        try:
            # Find response values at the two time points
            time1_idx = np.argmin(np.abs(time_data - time1))
            time2_idx = np.argmin(np.abs(time_data - time2))

            response_time1 = response_data[time1_idx]  # value1
            response_time2 = response_data[time2_idx]  # value2

            # Calculate %BB using the formula
            if response_time1 != 0:  # Avoid division by zero
                bb_percentage = (1 - response_time2/response_time1 - 0.1) * 100
            else:
                bb_percentage = 0

            return bb_percentage, response_time1, response_time2

        except Exception as e:
            logging.error(f"Error calculating %BB: {e}")
            return None, None, None

    def _sort_sensors(self, sensors):
        """Sort sensors by column number first (A1, B1, C1, A2, B2, C2...)"""
        import re

        def sort_key(sensor):
            loc = sensor.sensor_location
            # Extract letter and number parts (e.g., "A1" -> ("A", 1))
            match = re.match(r'([A-Z]+)(\d+)', loc)
            if match:
                letter, number = match.groups()
                # Sort by number first, then by letter (column-major order)
                return (int(number), letter)
            return (999, loc)  # Fallback for non-standard formats

        return sorted(sensors, key=sort_key)

    def get_results_table(self) -> pd.DataFrame:
        """Return results as DataFrame with proper sorting"""
        if not self.results:
            return pd.DataFrame()

        # Custom sort function for sensor locations (A1, B1, C1... then A2, B2, C2...)
        def sort_sensor_key(sample):
            import re
            loc = sample['sensor_location']
            # Extract letter and number parts (e.g., "A1" -> ("A", 1))
            match = re.match(r'([A-Z]+)(\d+)', loc)
            if match:
                letter, number = match.groups()
                # Sort by number first, then by letter (column-major order)
                return (int(number), letter)
            return (999, loc)  # Fallback for non-standard formats

        # Sort samples by column number first
        sorted_samples = sorted(self.results['samples'], key=sort_sensor_key)

        # Build table rows
        rows = []
        bb_time1 = float(self.parameters.get('bb_time1', 450.0))
        bb_time2 = float(self.parameters.get('bb_time2', 520.0))

        for sample in sorted_samples:
            row = {
                'Sensor': sample['sensor_location'],
                'Sample ID': sample['sample_id'],
                'ProA Slope (nm/s)': f"{sample['proa_slope']:.6f}" if sample['proa_slope'] is not None else 'N/A',
                'ProA R²': f"{sample['proa_r2']:.4f}" if sample['proa_r2'] is not None else 'N/A',
                'Kappa Slope (nm/s)': f"{sample['kappa_slope']:.6f}" if sample['kappa_slope'] is not None else 'N/A',
                'Kappa R²': f"{sample['kappa_r2']:.4f}" if sample['kappa_r2'] is not None else 'N/A',
            }

            # Add %BB results
            if sample.get('bb_percentage') is not None:
                row['%BB'] = f"{sample['bb_percentage']:.1f}%"
                row[f'Resp@{bb_time1:.0f}s'] = f"{sample['bb_resp1']:.4f}" if sample.get('bb_resp1') is not None else 'N/A'
                row[f'Resp@{bb_time2:.0f}s'] = f"{sample['bb_resp2']:.4f}" if sample.get('bb_resp2') is not None else 'N/A'
            else:
                row['%BB'] = 'N/A'
                row[f'Resp@{bb_time1:.0f}s'] = 'N/A'
                row[f'Resp@{bb_time2:.0f}s'] = 'N/A'

            # Add concentrations if calculated
            if sample.get('proa_concentration') is not None:
                units = sample.get('concentration_units', 'µg/mL')
                row['ProA Conc.'] = f"{sample['proa_concentration']:.2f} {units}"
            else:
                row['ProA Conc.'] = 'N/A'

            if sample.get('kappa_concentration') is not None:
                units = sample.get('concentration_units', 'µg/mL')
                row['Kappa Conc.'] = f"{sample['kappa_concentration']:.2f} {units}"
            else:
                row['Kappa Conc.'] = 'N/A'

            rows.append(row)

        return pd.DataFrame(rows)

    def get_plot_figures(self) -> Dict[str, go.Figure]:
        """
        Generate analysis plots

        Returns only the binding curves plot with shaded analysis regions.
        Standard curves are accessed separately via get_standard_curves_figure().
        """
        if not self.results:
            return {}

        figures = {}

        # Create region-shaded binding curves overview with baseline correction
        # This is the ONLY plot shown in the main analysis view
        binding_curves_fig = self.get_region_shaded_binding_curves()
        if binding_curves_fig:
            figures['binding_curves_with_regions'] = binding_curves_fig

        return figures

    def get_standard_curves_figure(self) -> go.Figure:
        """
        Get standard curve plots separately for Standards tab

        Returns enhanced standard curves with residuals if available.
        """
        if not self.results:
            return None

        # Create enhanced standard curve plots if available
        if self.results['proa_curve'] or self.results['kappa_curve']:
            return self._create_enhanced_standard_curves()

        return None

    def _create_enhanced_standard_curves(self) -> go.Figure:
        """Create enhanced standard curve plots with annotations and better styling"""
        # Determine layout based on which curves exist
        has_proa = self.results.get('proa_curve') is not None
        has_kappa = self.results.get('kappa_curve') is not None

        if has_proa and has_kappa:
            # Create 2x2 layout: Top row = curves, Bottom row = residuals
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=['ProA Standard Curve', 'Kappa Standard Curve',
                               'ProA Residuals', 'Kappa Residuals'],
                vertical_spacing=0.15,
                horizontal_spacing=0.12
            )

            # ProA curve and residuals
            if has_proa:
                self._add_standard_curve_to_subplot(fig, self.results['proa_curve'],
                                                    row=1, col=1, color='#28a745', name='ProA')
                self._add_residuals_to_subplot(fig, self.results['proa_curve'],
                                               row=2, col=1, color='#28a745')

            # Kappa curve and residuals
            if has_kappa:
                self._add_standard_curve_to_subplot(fig, self.results['kappa_curve'],
                                                    row=1, col=2, color='#007bff', name='Kappa')
                self._add_residuals_to_subplot(fig, self.results['kappa_curve'],
                                               row=2, col=2, color='#007bff')

            # Update axes labels
            fig.update_xaxes(title_text="Concentration (µg/mL)", row=1, col=1)
            fig.update_xaxes(title_text="Concentration (µg/mL)", row=1, col=2)
            fig.update_xaxes(title_text="Concentration (µg/mL)", row=2, col=1)
            fig.update_xaxes(title_text="Concentration (µg/mL)", row=2, col=2)

            fig.update_yaxes(title_text="Slope (nm/s)", row=1, col=1)
            fig.update_yaxes(title_text="Slope (nm/s)", row=1, col=2)
            fig.update_yaxes(title_text="Residual (nm/s)", row=2, col=1)
            fig.update_yaxes(title_text="Residual (nm/s)", row=2, col=2)

        else:
            # Single curve layout
            fig = make_subplots(
                rows=2, cols=1,
                subplot_titles=['Standard Curve', 'Residuals'],
                vertical_spacing=0.15
            )

            curve = self.results.get('proa_curve') or self.results.get('kappa_curve')
            color = '#28a745' if has_proa else '#007bff'
            name = 'ProA' if has_proa else 'Kappa'

            self._add_standard_curve_to_subplot(fig, curve, row=1, col=1, color=color, name=name)
            self._add_residuals_to_subplot(fig, curve, row=2, col=1, color=color)

            fig.update_xaxes(title_text="Concentration (µg/mL)", row=1, col=1)
            fig.update_xaxes(title_text="Concentration (µg/mL)", row=2, col=1)
            fig.update_yaxes(title_text="Slope (nm/s)", row=1, col=1)
            fig.update_yaxes(title_text="Residual (nm/s)", row=2, col=1)

        fig.update_layout(
            height=600 if (has_proa and has_kappa) else 500,
            showlegend=True,
            template='plotly_white'
        )

        return fig

    def _add_standard_curve_to_subplot(self, fig, curve, row, col, color, name):
        """Add standard curve with enhanced styling to subplot"""
        concs = curve['concentrations']
        responses = curve['responses']

        # Data points with larger markers
        fig.add_trace(
            go.Scatter(
                x=concs,
                y=responses,
                mode='markers',
                name=f'{name} Standards',
                marker=dict(size=12, color=color, line=dict(width=2, color='white')),
                hovertemplate='Conc: %{x:.2f} µg/mL<br>Slope: %{y:.6f} nm/s<extra></extra>'
            ),
            row=row, col=col
        )

        # Fit line
        x_range = np.linspace(min(concs), max(concs), 100)
        y_fit = curve['slope'] * x_range + curve['intercept']
        fig.add_trace(
            go.Scatter(
                x=x_range,
                y=y_fit,
                mode='lines',
                name=f'{name} Fit',
                line=dict(color=color, width=3, dash='dash'),
                showlegend=True,
                hoverinfo='skip'
            ),
            row=row, col=col
        )

        # Add equation and R² as annotation
        equation_text = (f"y = {curve['slope']:.6f}x + {curve['intercept']:.6f}<br>"
                        f"R² = {curve['r_squared']:.4f}")

        fig.add_annotation(
            text=equation_text,
            xref=f'x{col if row == 1 else col + 2}',
            yref=f'y{col if row == 1 else col + 2}',
            x=min(concs) + (max(concs) - min(concs)) * 0.05,
            y=max(responses) - (max(responses) - min(responses)) * 0.1,
            showarrow=False,
            font=dict(size=11, family='monospace'),
            bgcolor='rgba(255,255,255,0.8)',
            bordercolor=color,
            borderwidth=2,
            borderpad=5,
            align='left'
        )

        # Add concentration labels on points
        for i, (conc, resp) in enumerate(zip(concs, responses)):
            fig.add_annotation(
                text=f"{conc:.1f}",
                x=conc,
                y=resp,
                xref=f'x{col if row == 1 else col + 2}',
                yref=f'y{col if row == 1 else col + 2}',
                showarrow=True,
                arrowhead=2,
                arrowsize=1,
                arrowwidth=1,
                arrowcolor=color,
                ax=0,
                ay=-30,
                font=dict(size=9, color=color)
            )

    def _add_residuals_to_subplot(self, fig, curve, row, col, color):
        """Add residual plot to subplot"""
        concs = np.array(curve['concentrations'])
        measured = np.array(curve['responses'])
        fitted = curve['slope'] * concs + curve['intercept']
        residuals = measured - fitted

        # Residual points
        fig.add_trace(
            go.Scatter(
                x=concs,
                y=residuals,
                mode='markers',
                name='Residuals',
                marker=dict(size=10, color=color),
                showlegend=False,
                hovertemplate='Conc: %{x:.2f}<br>Residual: %{y:.6f}<extra></extra>'
            ),
            row=row, col=col
        )

        # Zero line
        fig.add_hline(
            y=0,
            line_dash="dash",
            line_color="gray",
            opacity=0.5,
            row=row, col=col
        )

    def get_region_shaded_binding_curves(self, selected_sensors=None) -> go.Figure:
        """Create binding curves plot with shaded analysis regions including %BB"""
        if not self.experiment:
            return None

        # Resolve step-based parameters to absolute times
        # Baseline
        baseline_step = self.parameters.get('baseline_step', 1)
        baseline_start_offset = float(self.parameters.get('baseline_start_offset', 0.0))
        baseline_end_offset = float(self.parameters.get('baseline_end_offset', 10.0))
        baseline_start = self._resolve_step_time(baseline_step, baseline_start_offset) or 0.0
        baseline_end = self._resolve_step_time(baseline_step, baseline_end_offset) or 10.0

        # ProA
        proa_step = self.parameters.get('proa_step')
        proa_start_offset = float(self.parameters.get('proa_start_offset', 0.0))
        proa_end_offset = float(self.parameters.get('proa_end_offset', 10.0))
        proa_start = self._resolve_step_time(proa_step, proa_start_offset)
        proa_end = self._resolve_step_time(proa_step, proa_end_offset)

        # Kappa
        kappa_step = self.parameters.get('kappa_step')
        kappa_start_offset = float(self.parameters.get('kappa_start_offset', 0.0))
        kappa_end_offset = float(self.parameters.get('kappa_end_offset', 10.0))
        kappa_start = self._resolve_step_time(kappa_step, kappa_start_offset)
        kappa_end = self._resolve_step_time(kappa_step, kappa_end_offset)

        # %BB
        bb_step = self.parameters.get('bb_step')
        bb_time1_offset = float(self.parameters.get('bb_time1_offset', 0.0))
        bb_time2_offset = float(self.parameters.get('bb_time2_offset', 10.0))
        bb_time1 = self._resolve_step_time(bb_step, bb_time1_offset)
        bb_time2 = self._resolve_step_time(bb_step, bb_time2_offset)

        use_baseline = self.parameters.get('use_baseline_correction', False)

        # Determine which sensors to plot
        sensors_to_plot = self.sensors
        if selected_sensors:
            sensors_to_plot = [s for s in self.sensors if s.sensor_location in selected_sensors]

        if not sensors_to_plot:
            return None

        # Sort sensors for consistent ordering
        sensors_to_plot = self._sort_sensors(sensors_to_plot)

        fig = go.Figure()

        # Color palette for sensors
        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b',
                 '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']

        # Get buffer baseline for correction (if available from results)
        buffer_time_plot = None
        buffer_response_plot = None
        if hasattr(self, 'results') and self.results:
            buffer_time_plot = self.results.get('buffer_time')
            buffer_response_plot = self.results.get('buffer_response')

        # Plot each sensor
        for idx, sensor in enumerate(sensors_to_plot):
            time_series = OctetTimeSeriesData.objects.filter(
                run_id=self.experiment.run_id,
                sensor_location=sensor.sensor_location
            ).order_by('time').values_list('time', 'response')

            if not time_series:
                continue

            times, responses = zip(*time_series)
            time_data = np.array(times)
            response_data = np.array(responses)

            # Apply two-step baseline correction for plotting
            corrected_response = self._apply_two_step_baseline_correction(
                time_data, response_data, buffer_time_plot, buffer_response_plot
            )

            color = colors[idx % len(colors)]

            fig.add_trace(go.Scatter(
                x=time_data,
                y=corrected_response,  # Use corrected data
                mode='lines',
                name=f"{sensor.sensor_location} - {sensor.sample_id}",
                line=dict(width=2, color=color),
                hovertemplate=f'<b>{sensor.sensor_location}</b><br>Time: %{{x:.2f}}s<br>Response: %{{y:.4f}} nm (corrected)<extra></extra>'
            ))

        # Add shaded regions for analysis windows
        # Get y-axis range for proper shading
        all_responses = []
        for sensor in sensors_to_plot:
            time_series = OctetTimeSeriesData.objects.filter(
                run_id=self.experiment.run_id,
                sensor_location=sensor.sensor_location
            ).values_list('response', flat=True)
            all_responses.extend(time_series)

        if all_responses:
            y_min = min(all_responses)
            y_max = max(all_responses)
            y_range = y_max - y_min
            y_min_plot = y_min - y_range * 0.1
            y_max_plot = y_max + y_range * 0.1

            # Baseline region (gray) - only if enabled
            if use_baseline and baseline_start is not None and baseline_end is not None:
                fig.add_vrect(
                    x0=baseline_start, x1=baseline_end,
                    fillcolor="gray", opacity=0.15,
                    layer="below", line_width=0,
                    annotation_text="Baseline",
                    annotation_position="top left",
                    annotation=dict(font_size=10, font_color="gray")
                )

            # ProA region (green) - only if parameters set
            if proa_start is not None and proa_end is not None:
                fig.add_vrect(
                    x0=proa_start, x1=proa_end,
                    fillcolor="green", opacity=0.15,
                    layer="below", line_width=0,
                    annotation_text="ProA Loading",
                    annotation_position="top left",
                    annotation=dict(font_size=10, font_color="green")
                )

            # %BB region (red) - only if parameters set
            if bb_time1 is not None and bb_time2 is not None:
                fig.add_vrect(
                    x0=bb_time1, x1=bb_time2,
                    fillcolor="red", opacity=0.15,
                    layer="below", line_width=0,
                    annotation_text="%BB Analysis",
                    annotation_position="top left",
                    annotation=dict(font_size=10, font_color="red")
                )

            # Kappa region (blue) - only if parameters set
            if kappa_start is not None and kappa_end is not None:
                fig.add_vrect(
                    x0=kappa_start, x1=kappa_end,
                    fillcolor="blue", opacity=0.15,
                    layer="below", line_width=0,
                    annotation_text="Kappa Concentration",
                    annotation_position="top left",
                    annotation=dict(font_size=10, font_color="blue")
                )

        fig.update_layout(
            title=f"{self.experiment.experiment_name} - Binding Curves with Analysis Regions",
            xaxis_title="Time (seconds)",
            yaxis_title="Response (nm)",
            template="plotly_white",
            hovermode='x unified',
            showlegend=True,
            legend=dict(
                orientation="v",
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=1.01
            ),
            height=600
        )

        return fig

    def get_sample_comparison_subplots(self, selected_sensor_locations: List[str]) -> go.Figure:
        """Create subplot grid showing individual samples with analysis regions and fit lines including %BB"""
        if not self.experiment or not selected_sensor_locations:
            return None

        # Get parameters
        proa_start = float(self.parameters['proa_start'])
        proa_end = float(self.parameters['proa_end'])
        kappa_start = float(self.parameters['kappa_start'])
        kappa_end = float(self.parameters['kappa_end'])
        bb_time1 = float(self.parameters['bb_time1'])
        bb_time2 = float(self.parameters['bb_time2'])
        use_baseline = self.parameters.get('use_baseline_correction', False)
        baseline_start = float(self.parameters.get('baseline_start', 0))
        baseline_end = float(self.parameters.get('baseline_end', 10))

        # Filter sensors
        selected_sensors = [s for s in self.sensors if s.sensor_location in selected_sensor_locations]

        if not selected_sensors:
            return None

        # Sort sensors for consistent ordering
        selected_sensors = self._sort_sensors(selected_sensors)

        # Get buffer baseline for correction (if available from results)
        buffer_time_plot = None
        buffer_response_plot = None
        if hasattr(self, 'results') and self.results:
            buffer_time_plot = self.results.get('buffer_time')
            buffer_response_plot = self.results.get('buffer_response')

        # Determine subplot grid layout
        n_samples = len(selected_sensors)
        n_cols = min(3, n_samples)  # Max 3 columns
        n_rows = int(np.ceil(n_samples / n_cols))

        # Create subplots
        subplot_titles = [f"{s.sensor_location} - {s.sample_id}" for s in selected_sensors]
        fig = make_subplots(
            rows=n_rows, cols=n_cols,
            subplot_titles=subplot_titles,
            vertical_spacing=0.12,
            horizontal_spacing=0.10
        )

        # Plot each sensor
        for idx, sensor in enumerate(selected_sensors):
            row = idx // n_cols + 1
            col = idx % n_cols + 1

            # Get time series data
            time_series = OctetTimeSeriesData.objects.filter(
                run_id=self.experiment.run_id,
                sensor_location=sensor.sensor_location
            ).order_by('time').values_list('time', 'response')

            if not time_series:
                continue

            times, responses = zip(*time_series)
            time_data = np.array(times)
            response_data = np.array(responses)

            # Apply two-step baseline correction
            corrected_response = self._apply_two_step_baseline_correction(
                time_data, response_data, buffer_time_plot, buffer_response_plot
            )

            # Main binding curve
            fig.add_trace(
                go.Scatter(
                    x=time_data,
                    y=corrected_response,  # Use corrected data
                    mode='lines',
                    name=sensor.sensor_location,
                    line=dict(width=2, color='#333333'),
                    showlegend=False,
                    hovertemplate='Time: %{x:.2f}s<br>Response: %{y:.4f} nm (corrected)<extra></extra>'
                ),
                row=row, col=col
            )

            # Add shaded regions
            y_min, y_max = corrected_response.min(), corrected_response.max()

            # Baseline region
            if use_baseline:
                fig.add_vrect(
                    x0=baseline_start, x1=baseline_end,
                    fillcolor="gray", opacity=0.15,
                    layer="below", line_width=0,
                    row=row, col=col
                )

            # ProA region with fit line
            fig.add_vrect(
                x0=proa_start, x1=proa_end,
                fillcolor="green", opacity=0.15,
                layer="below", line_width=0,
                row=row, col=col
            )

            # Add ProA fit line
            proa_mask = (time_data >= proa_start) & (time_data <= proa_end)
            if np.sum(proa_mask) >= 2:
                proa_times = time_data[proa_mask]
                proa_responses = corrected_response[proa_mask]  # Use corrected data
                coeffs = np.polyfit(proa_times, proa_responses, 1)
                fit_line = np.polyval(coeffs, proa_times)

                # Calculate R²
                ss_res = np.sum((proa_responses - fit_line) ** 2)
                ss_tot = np.sum((proa_responses - np.mean(proa_responses)) ** 2)
                r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

                fig.add_trace(
                    go.Scatter(
                        x=proa_times,
                        y=fit_line,
                        mode='lines',
                        line=dict(color='green', width=3, dash='dash'),
                        showlegend=False,
                        hovertemplate=f'ProA Fit<br>R² = {r2:.4f}<extra></extra>'
                    ),
                    row=row, col=col
                )

                # Add R² annotation
                fig.add_annotation(
                    text=f"ProA R²={r2:.3f}",
                    xref=f'x{idx+1}' if idx > 0 else 'x',
                    yref=f'y{idx+1}' if idx > 0 else 'y',
                    x=proa_start + (proa_end - proa_start) * 0.1,
                    y=y_min + (y_max - y_min) * 0.15,
                    showarrow=False,
                    font=dict(size=9, color='green'),
                    bgcolor='rgba(255,255,255,0.7)'
                )

            # %BB region (red)
            fig.add_vrect(
                x0=bb_time1, x1=bb_time2,
                fillcolor="red", opacity=0.15,
                layer="below", line_width=0,
                row=row, col=col
            )

            # Get %BB value for this sample if available
            if hasattr(self, 'results') and self.results:
                for sample in self.results.get('samples', []):
                    if sample['sensor_location'] == sensor.sensor_location:
                        bb_pct = sample.get('bb_percentage')
                        if bb_pct is not None:
                            # Add %BB annotation
                            fig.add_annotation(
                                text=f"%BB={bb_pct:.1f}%",
                                xref=f'x{idx+1}' if idx > 0 else 'x',
                                yref=f'y{idx+1}' if idx > 0 else 'y',
                                x=bb_time1 + (bb_time2 - bb_time1) * 0.1,
                                y=y_min + (y_max - y_min) * 0.25,
                                showarrow=False,
                                font=dict(size=9, color='red'),
                                bgcolor='rgba(255,255,255,0.7)'
                            )
                        break

            # Kappa region with fit line
            fig.add_vrect(
                x0=kappa_start, x1=kappa_end,
                fillcolor="blue", opacity=0.15,
                layer="below", line_width=0,
                row=row, col=col
            )

            # Add Kappa fit line
            kappa_mask = (time_data >= kappa_start) & (time_data <= kappa_end)
            if np.sum(kappa_mask) >= 2:
                kappa_times = time_data[kappa_mask]
                kappa_responses = corrected_response[kappa_mask]  # Use corrected data
                coeffs = np.polyfit(kappa_times, kappa_responses, 1)
                fit_line = np.polyval(coeffs, kappa_times)

                # Calculate R²
                ss_res = np.sum((kappa_responses - fit_line) ** 2)
                ss_tot = np.sum((kappa_responses - np.mean(kappa_responses)) ** 2)
                r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

                fig.add_trace(
                    go.Scatter(
                        x=kappa_times,
                        y=fit_line,
                        mode='lines',
                        line=dict(color='blue', width=3, dash='dash'),
                        showlegend=False,
                        hovertemplate=f'Kappa Fit<br>R² = {r2:.4f}<extra></extra>'
                    ),
                    row=row, col=col
                )

                # Add R² annotation
                fig.add_annotation(
                    text=f"Kappa R²={r2:.3f}",
                    xref=f'x{idx+1}' if idx > 0 else 'x',
                    yref=f'y{idx+1}' if idx > 0 else 'y',
                    x=kappa_start + (kappa_end - kappa_start) * 0.1,
                    y=y_min + (y_max - y_min) * 0.05,
                    showarrow=False,
                    font=dict(size=9, color='blue'),
                    bgcolor='rgba(255,255,255,0.7)'
                )

            # Update axis labels
            fig.update_xaxes(title_text="Time (s)", row=row, col=col)
            fig.update_yaxes(title_text="Response (nm)", row=row, col=col)

        # Update overall layout
        fig.update_layout(
            title=f"Sample Comparison - {self.experiment.experiment_name}",
            template="plotly_white",
            height=400 * n_rows,
            showlegend=False
        )

        return fig
