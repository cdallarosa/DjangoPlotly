"""
Theme Configuration for Plasma Stability V6
Provides consistent colors, spacing, typography, and transitions throughout the app
"""

# Color Palette
COLORS = {
    # Primary colors
    'primary': '#2563eb',      # Blue - primary actions
    'primary_hover': '#1d4ed8',
    'primary_light': '#dbeafe',

    # Secondary colors
    'secondary': '#6b7280',    # Gray - secondary elements
    'secondary_hover': '#4b5563',
    'secondary_light': '#f3f4f6',

    # Status colors
    'success': '#10b981',      # Green - success states
    'success_light': '#d1fae5',
    'warning': '#f59e0b',      # Orange - warnings
    'warning_light': '#fef3c7',
    'danger': '#dc2626',       # Red - errors/critical
    'danger_light': '#fee2e2',
    'info': '#8b5cf6',         # Purple - info
    'info_light': '#ede9fe',

    # Neutral colors
    'white': '#ffffff',
    'black': '#000000',
    'gray_50': '#f9fafb',
    'gray_100': '#f3f4f6',
    'gray_200': '#e5e7eb',
    'gray_300': '#d1d5db',
    'gray_400': '#9ca3af',
    'gray_500': '#6b7280',
    'gray_600': '#4b5563',
    'gray_700': '#374151',
    'gray_800': '#1f2937',
    'gray_900': '#111827',

    # Background colors
    'bg_primary': '#ffffff',
    'bg_secondary': '#f9fafb',
    'bg_tertiary': '#f3f4f6',

    # Text colors
    'text_primary': '#111827',
    'text_secondary': '#6b7280',
    'text_tertiary': '#9ca3af',
    'text_inverse': '#ffffff',

    # Border colors
    'border_light': '#e5e7eb',
    'border_medium': '#d1d5db',
    'border_dark': '#9ca3af',

    # Data visualization (for tables/charts)
    'data_high': '#10b981',     # Good values (high monomer)
    'data_medium': '#f59e0b',   # Medium values
    'data_low': '#dc2626',      # Poor values (low monomer)
}

# Spacing System (in pixels)
SPACING = {
    'xs': '4px',
    'sm': '8px',
    'md': '12px',
    'lg': '16px',
    'xl': '24px',
    'xxl': '32px',
    'xxxl': '48px',

    # Specific use cases
    'card_padding': '20px',
    'section_margin': '24px',
    'button_padding': '10px 20px',
    'input_padding': '8px 12px',
}

# Typography System
TYPOGRAPHY = {
    'font_family': "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif",

    # Font sizes
    'size_xs': '11px',
    'size_sm': '12px',
    'size_base': '14px',
    'size_md': '16px',
    'size_lg': '18px',
    'size_xl': '20px',
    'size_xxl': '24px',
    'size_xxxl': '32px',

    # Font weights
    'weight_normal': '400',
    'weight_medium': '500',
    'weight_semibold': '600',
    'weight_bold': '700',
    'weight_extrabold': '800',

    # Line heights
    'line_height_tight': '1.25',
    'line_height_normal': '1.5',
    'line_height_relaxed': '1.75',

    # Heading styles
    'h1': {'fontSize': '32px', 'fontWeight': '800', 'lineHeight': '1.25'},
    'h2': {'fontSize': '28px', 'fontWeight': '700', 'lineHeight': '1.25'},
    'h3': {'fontSize': '24px', 'fontWeight': '700', 'lineHeight': '1.25'},
    'h4': {'fontSize': '20px', 'fontWeight': '600', 'lineHeight': '1.25'},
    'h5': {'fontSize': '16px', 'fontWeight': '600', 'lineHeight': '1.5'},
    'h6': {'fontSize': '14px', 'fontWeight': '600', 'lineHeight': '1.5'},

    # Body styles
    'body': {'fontSize': '14px', 'fontWeight': '400', 'lineHeight': '1.5'},
    'body_sm': {'fontSize': '12px', 'fontWeight': '400', 'lineHeight': '1.5'},
    'caption': {'fontSize': '11px', 'fontWeight': '400', 'lineHeight': '1.5'},
}

# Transitions
TRANSITIONS = {
    'fast': 'all 0.15s ease-in-out',
    'normal': 'all 0.2s ease-in-out',
    'slow': 'all 0.3s ease-in-out',

    # Specific properties
    'color': 'color 0.2s ease-in-out',
    'background': 'background-color 0.2s ease-in-out',
    'transform': 'transform 0.2s ease-in-out',
    'opacity': 'opacity 0.2s ease-in-out',
}

# Border Radius
RADIUS = {
    'sm': '4px',
    'md': '6px',
    'lg': '8px',
    'xl': '12px',
    'full': '9999px',
}

# Shadows
SHADOWS = {
    'sm': '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
    'md': '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
    'lg': '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)',
    'xl': '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)',
}
