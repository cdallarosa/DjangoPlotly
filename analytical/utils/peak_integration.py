"""
Peak Integration Utilities

Provides multiple numerical integration algorithms for calculating peak areas
from chromatography time series data.

Supported methods:
- trapezoid: NumPy trapezoidal rule (fast, simple)
- simpson: SciPy Simpson's rule (more accurate for smooth peaks)
- custom: Custom baseline-corrected integration

Author: Claude Code
Created: 2025
"""

import numpy as np
from scipy import integrate
from typing import Tuple, Optional, Dict, Any


def find_baseline_minimum(y_data: np.ndarray, window_size: int = 10) -> float:
    """
    Estimate baseline using minimum values in sliding window.

    This is the simplest baseline method - takes the minimum of the first
    and last window regions. Works well for flat baselines.

    Args:
        y_data: Intensity values
        window_size: Size of sliding window for baseline estimation

    Returns:
        float: Estimated baseline value
    """
    if len(y_data) < window_size:
        return np.min(y_data)

    # Use minimum of first/last windows as baseline
    left_baseline = np.min(y_data[:window_size])
    right_baseline = np.min(y_data[-window_size:])

    return min(left_baseline, right_baseline)


def find_baseline_linear(y_data: np.ndarray, window_size: int = 10) -> Tuple[float, float]:
    """
    Estimate baseline using linear connection between start and end points.

    This is the industry-standard baseline method for chromatography.
    Uses MINIMUM values from first/last windows (valley-to-valley) to avoid
    including peak edges in baseline calculation.
    Better than average for noisy or sloping baselines.

    Args:
        y_data: Intensity values
        window_size: Size of sliding window for baseline estimation

    Returns:
        tuple: (slope, intercept) for baseline equation y = slope*x + intercept
    """
    if len(y_data) < window_size:
        baseline_value = np.mean(y_data)
        return 0.0, baseline_value

    # Use MINIMUM of first and last windows (valley-to-valley)
    # This prevents including peak edges in baseline calculation
    # which is the industry standard for chromatography
    left_baseline = np.min(y_data[:window_size])
    right_baseline = np.min(y_data[-window_size:])

    # Calculate slope and intercept for linear baseline
    # y = mx + b where x is index position
    slope = (right_baseline - left_baseline) / (len(y_data) - 1)
    intercept = left_baseline

    return slope, intercept


def find_baseline_polynomial(y_data: np.ndarray, window_size: int = 10, order: int = 2) -> np.ndarray:
    """
    Estimate baseline using polynomial curve fitting.

    Fits a polynomial (default 2nd order) to the minimum points across the peak.
    Best for complex baseline drift patterns.

    Args:
        y_data: Intensity values
        window_size: Size of sliding window for finding minimum points
        order: Polynomial order (2 = quadratic, 3 = cubic)

    Returns:
        ndarray: Polynomial coefficients for np.polyval()
    """
    if len(y_data) < window_size * 3:
        # Not enough points for polynomial, fall back to linear
        slope, intercept = find_baseline_linear(y_data, window_size)
        return np.array([slope, intercept])

    # Divide data into segments and find minimum in each
    num_segments = max(5, len(y_data) // window_size)
    segment_size = len(y_data) // num_segments

    x_baseline = []
    y_baseline = []

    for i in range(num_segments):
        start_idx = i * segment_size
        end_idx = min((i + 1) * segment_size, len(y_data))
        segment = y_data[start_idx:end_idx]

        if len(segment) > 0:
            min_idx = np.argmin(segment)
            x_baseline.append(start_idx + min_idx)
            y_baseline.append(segment[min_idx])

    # Fit polynomial to baseline points
    if len(x_baseline) > order:
        coeffs = np.polyfit(x_baseline, y_baseline, order)
        return coeffs
    else:
        # Fall back to linear
        slope, intercept = find_baseline_linear(y_data, window_size)
        return np.array([slope, intercept])


def find_baseline(
    y_data: np.ndarray,
    x_data: Optional[np.ndarray] = None,
    method: str = 'linear',
    window_size: int = 10
) -> Tuple[float, Any]:
    """
    Unified baseline calculation function supporting multiple methods.

    Args:
        y_data: Intensity values
        x_data: Optional time/position data (used for linear/polynomial)
        method: Baseline method ('minimum', 'linear', 'polynomial')
        window_size: Size of sliding window for baseline estimation

    Returns:
        tuple: (baseline_value, baseline_params)
            - For minimum: (baseline_value, None)
            - For linear: (baseline_start, (slope, intercept))
            - For polynomial: (baseline_start, coeffs)
    """
    if method == 'minimum':
        baseline_value = find_baseline_minimum(y_data, window_size)
        return baseline_value, None

    elif method == 'linear':
        slope, intercept = find_baseline_linear(y_data, window_size)
        # Return baseline at start (for backwards compatibility)
        baseline_start = intercept
        return baseline_start, (slope, intercept)

    elif method == 'polynomial':
        coeffs = find_baseline_polynomial(y_data, window_size)
        # Return baseline at start
        x_indices = np.arange(len(y_data))
        baseline_start = np.polyval(coeffs, 0)
        return baseline_start, coeffs

    else:
        # Default to linear
        slope, intercept = find_baseline_linear(y_data, window_size)
        baseline_start = intercept
        return baseline_start, (slope, intercept)


def apply_baseline_correction(
    y_data: np.ndarray,
    baseline_value: float,
    baseline_params: Any = None,
    method: str = 'linear'
) -> np.ndarray:
    """
    Apply baseline correction to intensity data.

    Args:
        y_data: Intensity values
        baseline_value: Baseline value at start
        baseline_params: Additional baseline parameters (slope, coeffs, etc.)
        method: Baseline method used

    Returns:
        ndarray: Baseline-corrected intensity values (no negative values)
    """
    if method == 'minimum':
        # Simple subtraction
        corrected = y_data - baseline_value

    elif method == 'linear':
        # Subtract linear baseline
        if baseline_params is not None:
            slope, intercept = baseline_params
            x_indices = np.arange(len(y_data))
            baseline_array = slope * x_indices + intercept
            corrected = y_data - baseline_array
        else:
            corrected = y_data - baseline_value

    elif method == 'polynomial':
        # Subtract polynomial baseline
        if baseline_params is not None:
            x_indices = np.arange(len(y_data))
            baseline_array = np.polyval(baseline_params, x_indices)
            corrected = y_data - baseline_array
        else:
            corrected = y_data - baseline_value

    else:
        corrected = y_data - baseline_value

    # No negative values
    return np.maximum(corrected, 0)


def calculate_signal_to_noise(
    peak_height: float,
    baseline_region: np.ndarray
) -> float:
    """
    Calculate signal-to-noise ratio.

    S/N = peak_height / std(baseline_region)

    Args:
        peak_height: Maximum peak height (after baseline correction)
        baseline_region: Baseline intensity values for noise calculation

    Returns:
        float: Signal-to-noise ratio
    """
    if len(baseline_region) < 2:
        return 0.0

    noise_std = np.std(baseline_region)
    if noise_std == 0:
        return float('inf') if peak_height > 0 else 0.0

    return peak_height / noise_std


def calculate_peak_width(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    peak_height: float,
    peak_rt_idx: int
) -> Tuple[float, float]:
    """
    Calculate peak width at half height and at base.

    Args:
        time_data: Time values for peak region
        intensity_data: Baseline-corrected intensity values
        peak_height: Maximum peak height
        peak_rt_idx: Index of peak maximum

    Returns:
        tuple: (width_at_half_height, width_at_base)
    """
    if len(time_data) < 3 or peak_height <= 0:
        return 0.0, 0.0

    # Width at half height (W50)
    half_height = peak_height / 2.0

    # Find left half-height point
    left_idx = peak_rt_idx
    while left_idx > 0 and intensity_data[left_idx] > half_height:
        left_idx -= 1

    # Interpolate for accurate left time
    if left_idx < peak_rt_idx and intensity_data[left_idx] < half_height:
        # Linear interpolation
        x1, x2 = time_data[left_idx], time_data[left_idx + 1]
        y1, y2 = intensity_data[left_idx], intensity_data[left_idx + 1]
        left_time = x1 + (half_height - y1) * (x2 - x1) / (y2 - y1) if y2 != y1 else x1
    else:
        left_time = time_data[left_idx]

    # Find right half-height point
    right_idx = peak_rt_idx
    while right_idx < len(intensity_data) - 1 and intensity_data[right_idx] > half_height:
        right_idx += 1

    # Interpolate for accurate right time
    if right_idx > peak_rt_idx and intensity_data[right_idx] < half_height:
        x1, x2 = time_data[right_idx - 1], time_data[right_idx]
        y1, y2 = intensity_data[right_idx - 1], intensity_data[right_idx]
        right_time = x1 + (half_height - y1) * (x2 - x1) / (y2 - y1) if y2 != y1 else x2
    else:
        right_time = time_data[right_idx]

    width_half_height = right_time - left_time

    # Width at base (5% height threshold)
    base_threshold = peak_height * 0.05

    # Find left base point
    left_base_idx = peak_rt_idx
    while left_base_idx > 0 and intensity_data[left_base_idx] > base_threshold:
        left_base_idx -= 1

    # Find right base point
    right_base_idx = peak_rt_idx
    while right_base_idx < len(intensity_data) - 1 and intensity_data[right_base_idx] > base_threshold:
        right_base_idx += 1

    width_base = time_data[right_base_idx] - time_data[left_base_idx]

    return float(width_half_height), float(width_base)


def calculate_tailing_factor(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    peak_rt_idx: int,
    peak_height: float
) -> float:
    """
    Calculate USP tailing factor.

    T = (a + b) / (2a)
    where a = distance from leading edge to peak center at 5% height
          b = distance from peak center to trailing edge at 5% height

    Args:
        time_data: Time values for peak region
        intensity_data: Baseline-corrected intensity values
        peak_rt_idx: Index of peak maximum
        peak_height: Maximum peak height

    Returns:
        float: USP tailing factor (1.0 = symmetric, > 1.0 = tailing)
    """
    if len(time_data) < 3 or peak_height <= 0:
        return 1.0

    # Calculate at 5% height (USP standard)
    threshold = peak_height * 0.05
    peak_rt = time_data[peak_rt_idx]

    # Find left point at 5% height
    left_idx = peak_rt_idx
    while left_idx > 0 and intensity_data[left_idx] > threshold:
        left_idx -= 1

    # Find right point at 5% height
    right_idx = peak_rt_idx
    while right_idx < len(intensity_data) - 1 and intensity_data[right_idx] > threshold:
        right_idx += 1

    # Calculate distances
    a = peak_rt - time_data[left_idx]  # Leading edge to center
    b = time_data[right_idx] - peak_rt  # Center to trailing edge

    if a <= 0:
        return 1.0

    tailing_factor = (a + b) / (2.0 * a)
    return float(tailing_factor)


def integrate_peak_trapezoid(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    start_time: float,
    end_time: float,
    baseline_correction: bool = True,
    baseline_method: str = 'linear',
    baseline_window_size: int = 10,
    calculate_quality_metrics: bool = True
) -> Dict[str, Any]:
    """
    Integrate peak area using trapezoidal rule with advanced baseline and quality metrics.

    Args:
        time_data: Array of retention times (minutes)
        intensity_data: Array of intensity values (mAU)
        start_time: Peak start time (minutes)
        end_time: Peak end time (minutes)
        baseline_correction: Whether to apply baseline correction
        baseline_method: Baseline method ('minimum', 'linear', 'polynomial')
        baseline_window_size: Window size for baseline calculation
        calculate_quality_metrics: Whether to calculate S/N, width, tailing

    Returns:
        dict: Integration results with area, height, RT, baseline, quality metrics
    """
    # Find indices for peak region
    mask = (time_data >= start_time) & (time_data <= end_time)
    peak_times = time_data[mask]
    peak_intensities = intensity_data[mask]

    if len(peak_times) < 2:
        return {
            'area': 0.0,
            'height': 0.0,
            'peak_retention_time': (start_time + end_time) / 2,
            'baseline': 0.0,
            'baseline_method': baseline_method,
            'method': 'trapezoid',
            'signal_to_noise': 0.0,
            'width_at_half_height': 0.0,
            'width_at_base': 0.0,
            'tailing_factor': 1.0
        }

    # Baseline correction
    baseline_value = 0.0
    baseline_params = None
    corrected_intensities = peak_intensities.copy()

    if baseline_correction:
        baseline_value, baseline_params = find_baseline(
            peak_intensities,
            method=baseline_method,
            window_size=baseline_window_size
        )
        corrected_intensities = apply_baseline_correction(
            peak_intensities,
            baseline_value,
            baseline_params,
            baseline_method
        )

    # Calculate area using trapezoidal rule
    area = np.trapz(corrected_intensities, peak_times)

    # Find peak maximum
    max_idx = np.argmax(corrected_intensities)
    peak_retention_time = peak_times[max_idx]
    height = corrected_intensities[max_idx]

    # Quality metrics
    signal_to_noise = 0.0
    width_half_height = 0.0
    width_base = 0.0
    tailing_factor = 1.0

    if calculate_quality_metrics and height > 0:
        # S/N ratio - use baseline region for noise
        baseline_region = np.concatenate([
            peak_intensities[:min(baseline_window_size, len(peak_intensities)//4)],
            peak_intensities[-min(baseline_window_size, len(peak_intensities)//4):]
        ])
        signal_to_noise = calculate_signal_to_noise(height, baseline_region)

        # Peak width
        width_half_height, width_base = calculate_peak_width(
            peak_times, corrected_intensities, height, max_idx
        )

        # Tailing factor
        tailing_factor = calculate_tailing_factor(
            peak_times, corrected_intensities, max_idx, height
        )

    return {
        'area': float(area),
        'height': float(height),
        'peak_retention_time': float(peak_retention_time),
        'baseline': float(baseline_value),
        'baseline_method': baseline_method,
        'method': 'trapezoid',
        'signal_to_noise': float(signal_to_noise),
        'width_at_half_height': float(width_half_height),
        'width_at_base': float(width_base),
        'tailing_factor': float(tailing_factor)
    }


def integrate_peak_simpson(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    start_time: float,
    end_time: float,
    baseline_correction: bool = True,
    baseline_method: str = 'linear',
    baseline_window_size: int = 10,
    calculate_quality_metrics: bool = True
) -> Dict[str, Any]:
    """
    Integrate peak area using Simpson's rule with advanced baseline and quality metrics.

    Args:
        time_data: Array of retention times (minutes)
        intensity_data: Array of intensity values (mAU)
        start_time: Peak start time (minutes)
        end_time: Peak end time (minutes)
        baseline_correction: Whether to apply baseline correction
        baseline_method: Baseline method ('minimum', 'linear', 'polynomial')
        baseline_window_size: Window size for baseline calculation
        calculate_quality_metrics: Whether to calculate S/N, width, tailing

    Returns:
        dict: Same format as integrate_peak_trapezoid
    """
    # Find indices for peak region
    mask = (time_data >= start_time) & (time_data <= end_time)
    peak_times = time_data[mask]
    peak_intensities = intensity_data[mask]

    if len(peak_times) < 3:
        # Fall back to trapezoid if not enough points
        return integrate_peak_trapezoid(
            time_data, intensity_data, start_time, end_time,
            baseline_correction, baseline_method, baseline_window_size,
            calculate_quality_metrics
        )

    # Baseline correction
    baseline_value = 0.0
    baseline_params = None
    corrected_intensities = peak_intensities.copy()

    if baseline_correction:
        baseline_value, baseline_params = find_baseline(
            peak_intensities,
            method=baseline_method,
            window_size=baseline_window_size
        )
        corrected_intensities = apply_baseline_correction(
            peak_intensities,
            baseline_value,
            baseline_params,
            baseline_method
        )

    # Calculate area using Simpson's rule
    area = integrate.simpson(corrected_intensities, peak_times)

    # Find peak maximum
    max_idx = np.argmax(corrected_intensities)
    peak_retention_time = peak_times[max_idx]
    height = corrected_intensities[max_idx]

    # Quality metrics
    signal_to_noise = 0.0
    width_half_height = 0.0
    width_base = 0.0
    tailing_factor = 1.0

    if calculate_quality_metrics and height > 0:
        baseline_region = np.concatenate([
            peak_intensities[:min(baseline_window_size, len(peak_intensities)//4)],
            peak_intensities[-min(baseline_window_size, len(peak_intensities)//4):]
        ])
        signal_to_noise = calculate_signal_to_noise(height, baseline_region)
        width_half_height, width_base = calculate_peak_width(
            peak_times, corrected_intensities, height, max_idx
        )
        tailing_factor = calculate_tailing_factor(
            peak_times, corrected_intensities, max_idx, height
        )

    return {
        'area': float(area),
        'height': float(height),
        'peak_retention_time': float(peak_retention_time),
        'baseline': float(baseline_value),
        'baseline_method': baseline_method,
        'method': 'simpson',
        'signal_to_noise': float(signal_to_noise),
        'width_at_half_height': float(width_half_height),
        'width_at_base': float(width_base),
        'tailing_factor': float(tailing_factor)
    }


def integrate_peak(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    start_time: float,
    end_time: float,
    method: str = 'trapezoid',
    baseline_correction: bool = True,
    baseline_method: str = 'linear',
    baseline_window_size: int = 10,
    calculate_quality_metrics: bool = True
) -> Dict[str, Any]:
    """
    Integrate peak area using specified method with advanced parameters.

    Args:
        time_data: Array of retention times (minutes)
        intensity_data: Array of intensity values (mAU)
        start_time: Peak start time (minutes)
        end_time: Peak end time (minutes)
        method: Integration method ('trapezoid', 'simpson', 'custom')
        baseline_correction: Whether to apply baseline correction
        baseline_method: Baseline method ('minimum', 'linear', 'polynomial')
        baseline_window_size: Window size for baseline calculation
        calculate_quality_metrics: Whether to calculate quality metrics

    Returns:
        dict: Integration results with area, height, RT, baseline, quality metrics

    Raises:
        ValueError: If invalid method specified
    """
    # Convert to numpy arrays if needed
    time_data = np.asarray(time_data)
    intensity_data = np.asarray(intensity_data)

    # Validate inputs
    if len(time_data) != len(intensity_data):
        raise ValueError("time_data and intensity_data must have same length")

    if start_time >= end_time:
        raise ValueError("start_time must be less than end_time")

    # Route to appropriate integration method
    if method == 'trapezoid':
        return integrate_peak_trapezoid(
            time_data, intensity_data, start_time, end_time,
            baseline_correction, baseline_method, baseline_window_size,
            calculate_quality_metrics
        )
    elif method == 'simpson':
        return integrate_peak_simpson(
            time_data, intensity_data, start_time, end_time,
            baseline_correction, baseline_method, baseline_window_size,
            calculate_quality_metrics
        )
    elif method == 'custom':
        # For now, use trapezoid as custom (can be extended later)
        result = integrate_peak_trapezoid(
            time_data, intensity_data, start_time, end_time,
            baseline_correction, baseline_method, baseline_window_size,
            calculate_quality_metrics
        )
        result['method'] = 'custom'
        return result
    else:
        raise ValueError(f"Invalid integration method: {method}. Use 'trapezoid', 'simpson', or 'custom'")


def integrate_all_peaks(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    peak_boundaries: list,
    method: str = 'trapezoid',
    baseline_correction: bool = True,
    baseline_method: str = 'linear',
    baseline_window_size: int = 10,
    calculate_quality_metrics: bool = True
) -> list:
    """
    Integrate multiple peaks from a single chromatogram with advanced parameters.

    Args:
        time_data: Array of retention times (minutes)
        intensity_data: Array of intensity values (mAU)
        peak_boundaries: List of (start_time, end_time) tuples
        method: Integration method
        baseline_correction: Whether to apply baseline correction
        baseline_method: Baseline method ('minimum', 'linear', 'polynomial')
        baseline_window_size: Window size for baseline calculation
        calculate_quality_metrics: Whether to calculate quality metrics

    Returns:
        list: List of integration result dicts with metrics, one per peak
    """
    results = []

    for start_time, end_time in peak_boundaries:
        result = integrate_peak(
            time_data, intensity_data, start_time, end_time,
            method, baseline_correction, baseline_method,
            baseline_window_size, calculate_quality_metrics
        )
        results.append(result)

    # Calculate percent areas
    total_area = sum(r['area'] for r in results)
    if total_area > 0:
        for result in results:
            result['percent_area'] = (result['area'] / total_area) * 100
    else:
        for result in results:
            result['percent_area'] = 0.0

    return results
