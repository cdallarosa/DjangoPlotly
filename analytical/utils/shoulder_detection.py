"""
SEC Shoulder Detection Utilities

Advanced peak detection algorithms to identify shoulder peaks in Size Exclusion Chromatography data.
Uses second derivative analysis and scipy.signal.find_peaks() for robust shoulder detection.

Key Methods:
- find_shoulders_second_derivative(): Second derivative zero-crossing method
- find_shoulders_peak_detection(): scipy.signal.find_peaks with prominence thresholds
- suggest_peak_splits(): Automatically suggest where to split peaks based on shoulders

Author: Claude Code
Created: 2025
"""

import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d
from typing import List, Tuple, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


def smooth_data(y_data: np.ndarray, sigma: float = 2.0) -> np.ndarray:
    """
    Smooth data using Gaussian filter to reduce noise before derivative calculation.

    Args:
        y_data: Intensity values
        sigma: Standard deviation for Gaussian kernel (higher = more smoothing)

    Returns:
        np.ndarray: Smoothed intensity data
    """
    return gaussian_filter1d(y_data, sigma=sigma)


def calculate_second_derivative(time_data: np.ndarray, intensity_data: np.ndarray,
                                smooth_sigma: float = 2.0) -> np.ndarray:
    """
    Calculate second derivative of chromatogram using central difference method.

    Second derivative zero-crossings indicate inflection points (potential shoulders).

    Args:
        time_data: Retention time array (minutes)
        intensity_data: Intensity values (mAU)
        smooth_sigma: Gaussian smoothing sigma (default: 2.0)

    Returns:
        np.ndarray: Second derivative values
    """
    # Smooth data first to reduce noise amplification
    smoothed = smooth_data(intensity_data, sigma=smooth_sigma)

    # Calculate first derivative (gradient)
    first_deriv = np.gradient(smoothed, time_data)

    # Calculate second derivative
    second_deriv = np.gradient(first_deriv, time_data)

    return second_deriv


def find_zero_crossings(second_derivative: np.ndarray) -> np.ndarray:
    """
    Find zero-crossings in second derivative (inflection points).

    Args:
        second_derivative: Second derivative array

    Returns:
        np.ndarray: Indices of zero-crossings
    """
    # Find where sign changes (zero crossings)
    sign_changes = np.diff(np.sign(second_derivative))
    zero_crossings = np.where(sign_changes != 0)[0]

    return zero_crossings


def find_shoulders_second_derivative(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    peak_start: float,
    peak_end: float,
    min_shoulder_height_ratio: float = 0.05,
    smooth_sigma: float = 2.0
) -> List[Dict[str, Any]]:
    """
    Detect shoulders using second derivative zero-crossing method.

    This method finds inflection points (zero-crossings in 2nd derivative) which indicate
    potential shoulders. Filters results by minimum height ratio.

    Args:
        time_data: Retention time array (minutes)
        intensity_data: Intensity values (mAU)
        peak_start: Peak start time
        peak_end: Peak end time
        min_shoulder_height_ratio: Minimum height ratio vs peak max (default: 0.05 = 5%)
        smooth_sigma: Gaussian smoothing parameter

    Returns:
        List of dicts with shoulder information:
        {
            'retention_time': float,
            'intensity': float,
            'height_ratio': float,
            'method': 'second_derivative'
        }
    """
    # Extract peak region
    mask = (time_data >= peak_start) & (time_data <= peak_end)
    if mask.sum() < 10:
        return []

    peak_times = time_data[mask]
    peak_intensities = intensity_data[mask]

    # Calculate second derivative
    second_deriv = calculate_second_derivative(peak_times, peak_intensities, smooth_sigma)

    # Find zero crossings
    zero_crossings = find_zero_crossings(second_deriv)

    # Filter by height ratio
    peak_max = np.max(peak_intensities)
    min_height = peak_max * min_shoulder_height_ratio

    shoulders = []
    for idx in zero_crossings:
        if 0 < idx < len(peak_intensities) - 1:  # Exclude edges
            rt = peak_times[idx]
            intensity = peak_intensities[idx]

            if intensity >= min_height:
                shoulders.append({
                    'retention_time': float(rt),
                    'intensity': float(intensity),
                    'height_ratio': float(intensity / peak_max),
                    'index': idx,
                    'method': 'second_derivative'
                })

    return shoulders


def find_shoulders_peak_detection(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    peak_start: float,
    peak_end: float,
    prominence_ratio: float = 0.05,
    width_min: int = 3,
    smooth_sigma: float = 2.0
) -> List[Dict[str, Any]]:
    """
    Detect shoulders using scipy.signal.find_peaks with prominence and width thresholds.

    This method uses scipy's advanced peak finding with:
    - Prominence: How much a peak stands out from surrounding baseline
    - Width: Minimum peak width in data points

    Args:
        time_data: Retention time array (minutes)
        intensity_data: Intensity values (mAU)
        peak_start: Peak start time
        peak_end: Peak end time
        prominence_ratio: Minimum prominence as ratio of max height (default: 0.05 = 5%)
        width_min: Minimum peak width in data points (default: 3)
        smooth_sigma: Gaussian smoothing parameter

    Returns:
        List of dicts with shoulder information:
        {
            'retention_time': float,
            'intensity': float,
            'prominence': float,
            'width': float,
            'confidence': float (0-1),
            'method': 'scipy_find_peaks'
        }
    """
    # Extract peak region
    mask = (time_data >= peak_start) & (time_data <= peak_end)
    if mask.sum() < 10:
        return []

    peak_times = time_data[mask]
    peak_intensities = intensity_data[mask]

    # Smooth data
    smoothed = smooth_data(peak_intensities, sigma=smooth_sigma)

    # Calculate minimum prominence
    peak_max = np.max(smoothed)
    min_prominence = peak_max * prominence_ratio

    # Find peaks using scipy
    peaks, properties = signal.find_peaks(
        smoothed,
        prominence=min_prominence,
        width=width_min
    )

    # Build shoulder list
    shoulders = []
    for i, peak_idx in enumerate(peaks):
        rt = peak_times[peak_idx]
        intensity = smoothed[peak_idx]
        prominence = properties['prominences'][i]
        width = properties['widths'][i]

        # Calculate confidence based on prominence and width
        # Higher prominence and wider peaks = higher confidence
        prominence_score = min(prominence / (peak_max * 0.2), 1.0)  # Normalize to 0-1
        width_score = min(width / 10.0, 1.0)  # Normalize to 0-1 (10 points = max)
        confidence = (prominence_score + width_score) / 2

        shoulders.append({
            'retention_time': float(rt),
            'intensity': float(intensity),
            'prominence': float(prominence),
            'width': float(width),
            'height_ratio': float(intensity / peak_max),
            'confidence': float(confidence),
            'index': peak_idx,
            'method': 'scipy_find_peaks'
        })

    return shoulders


def suggest_peak_splits(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    peak_start: float,
    peak_end: float,
    method: str = 'combined',
    confidence_threshold: float = 0.3
) -> List[Dict[str, Any]]:
    """
    Suggest where to split a peak based on detected shoulders.

    Combines multiple shoulder detection methods and returns high-confidence suggestions.

    Args:
        time_data: Retention time array (minutes)
        intensity_data: Intensity values (mAU)
        peak_start: Peak start time
        peak_end: Peak end time
        method: Detection method ('second_derivative', 'scipy_find_peaks', 'combined')
        confidence_threshold: Minimum confidence to include (0-1, default: 0.3)

    Returns:
        List of dicts with shoulder split suggestions:
        {
            'split_time': float,  # Suggested split retention time
            'confidence': float,  # Confidence score (0-1)
            'left_peak': (start, split),  # Suggested left peak boundaries
            'right_peak': (split, end),  # Suggested right peak boundaries
            'method': str
        }
    """
    suggestions = []

    if method in ['second_derivative', 'combined']:
        shoulders_2d = find_shoulders_second_derivative(
            time_data, intensity_data, peak_start, peak_end
        )

        for shoulder in shoulders_2d:
            # For second derivative, confidence = height_ratio (simple but effective)
            confidence = shoulder['height_ratio']

            if confidence >= confidence_threshold:
                suggestions.append({
                    'split_time': shoulder['retention_time'],
                    'confidence': confidence,
                    'left_peak': (peak_start, shoulder['retention_time']),
                    'right_peak': (shoulder['retention_time'], peak_end),
                    'method': 'second_derivative'
                })

    if method in ['scipy_find_peaks', 'combined']:
        shoulders_sp = find_shoulders_peak_detection(
            time_data, intensity_data, peak_start, peak_end
        )

        for shoulder in shoulders_sp:
            if shoulder['confidence'] >= confidence_threshold:
                suggestions.append({
                    'split_time': shoulder['retention_time'],
                    'confidence': shoulder['confidence'],
                    'left_peak': (peak_start, shoulder['retention_time']),
                    'right_peak': (shoulder['retention_time'], peak_end),
                    'method': 'scipy_find_peaks'
                })

    # If combined, merge suggestions from both methods
    if method == 'combined' and len(suggestions) > 1:
        # Group suggestions within 0.1 min of each other
        merged = []
        used = set()

        for i, s1 in enumerate(suggestions):
            if i in used:
                continue

            # Find nearby suggestions
            nearby = [s1]
            for j, s2 in enumerate(suggestions[i+1:], start=i+1):
                if abs(s1['split_time'] - s2['split_time']) < 0.1:
                    nearby.append(s2)
                    used.add(j)

            # Merge by averaging and taking max confidence
            avg_time = np.mean([s['split_time'] for s in nearby])
            max_conf = max([s['confidence'] for s in nearby])

            merged.append({
                'split_time': avg_time,
                'confidence': max_conf,
                'left_peak': (peak_start, avg_time),
                'right_peak': (avg_time, peak_end),
                'method': 'combined'
            })

        suggestions = merged

    # Sort by confidence (highest first)
    suggestions.sort(key=lambda x: x['confidence'], reverse=True)

    logger.info(f"Found {len(suggestions)} shoulder split suggestions for peak {peak_start:.2f}-{peak_end:.2f}")

    return suggestions


def visualize_shoulder_detection(
    time_data: np.ndarray,
    intensity_data: np.ndarray,
    peak_start: float,
    peak_end: float,
    shoulders: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Prepare data for visualizing shoulder detection results.

    Returns traces and annotations for Plotly visualization.

    Args:
        time_data: Retention time array
        intensity_data: Intensity values
        peak_start: Peak start time
        peak_end: Peak end time
        shoulders: List of detected shoulders

    Returns:
        Dict with:
        {
            'peak_trace': {'x': [...], 'y': [...]},
            'shoulder_markers': [{'x': t, 'y': i, 'confidence': c}, ...],
            'second_derivative': {'x': [...], 'y': [...]}
        }
    """
    # Extract peak region
    mask = (time_data >= peak_start) & (time_data <= peak_end)
    peak_times = time_data[mask]
    peak_intensities = intensity_data[mask]

    # Calculate second derivative for visualization
    second_deriv = calculate_second_derivative(peak_times, peak_intensities)

    # Prepare shoulder markers
    markers = []
    for shoulder in shoulders:
        markers.append({
            'x': shoulder['retention_time'],
            'y': shoulder['intensity'],
            'confidence': shoulder.get('confidence', shoulder.get('height_ratio', 0.5)),
            'method': shoulder.get('method', 'unknown')
        })

    return {
        'peak_trace': {
            'x': peak_times.tolist(),
            'y': peak_intensities.tolist()
        },
        'shoulder_markers': markers,
        'second_derivative': {
            'x': peak_times.tolist(),
            'y': second_deriv.tolist()
        }
    }
