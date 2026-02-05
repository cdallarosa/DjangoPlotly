"""
Reusable Style Dictionaries for Plasma Stability V6
Uses theme values to create consistent, reusable component styles
"""

from .theme import COLORS, SPACING, TYPOGRAPHY, TRANSITIONS, RADIUS, SHADOWS

# Button Styles
STYLES = {
    'button_primary': {
        'backgroundColor': COLORS['primary'],
        'color': COLORS['white'],
        'border': 'none',
        'padding': SPACING['button_padding'],
        'fontSize': TYPOGRAPHY['size_base'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
        'borderRadius': RADIUS['md'],
        'cursor': 'pointer',
        'transition': TRANSITIONS['normal'],
        'boxShadow': SHADOWS['sm'],
    },

    'button_secondary': {
        'backgroundColor': COLORS['secondary'],
        'color': COLORS['white'],
        'border': 'none',
        'padding': SPACING['button_padding'],
        'fontSize': TYPOGRAPHY['size_base'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
        'borderRadius': RADIUS['md'],
        'cursor': 'pointer',
        'transition': TRANSITIONS['normal'],
        'boxShadow': SHADOWS['sm'],
    },

    'button_success': {
        'backgroundColor': COLORS['success'],
        'color': COLORS['white'],
        'border': 'none',
        'padding': SPACING['button_padding'],
        'fontSize': TYPOGRAPHY['size_base'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
        'borderRadius': RADIUS['md'],
        'cursor': 'pointer',
        'transition': TRANSITIONS['normal'],
        'boxShadow': SHADOWS['sm'],
    },

    'button_danger': {
        'backgroundColor': COLORS['danger'],
        'color': COLORS['white'],
        'border': 'none',
        'padding': SPACING['button_padding'],
        'fontSize': TYPOGRAPHY['size_base'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
        'borderRadius': RADIUS['md'],
        'cursor': 'pointer',
        'transition': TRANSITIONS['normal'],
        'boxShadow': SHADOWS['sm'],
    },

    'button_outline': {
        'backgroundColor': 'transparent',
        'color': COLORS['primary'],
        'border': f"2px solid {COLORS['primary']}",
        'padding': SPACING['button_padding'],
        'fontSize': TYPOGRAPHY['size_base'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
        'borderRadius': RADIUS['md'],
        'cursor': 'pointer',
        'transition': TRANSITIONS['normal'],
    },

    # Card Styles
    'card': {
        'backgroundColor': COLORS['white'],
        'borderRadius': RADIUS['lg'],
        'boxShadow': SHADOWS['md'],
        'padding': SPACING['card_padding'],
        'marginBottom': SPACING['section_margin'],
        'border': f"1px solid {COLORS['border_light']}",
    },

    'card_header': {
        'borderBottom': f"1px solid {COLORS['border_light']}",
        'paddingBottom': SPACING['md'],
        'marginBottom': SPACING['lg'],
    },

    # Container Styles
    'container_main': {
        'maxWidth': 'min(1400px, 95vw)',
        'margin': '0 auto',
        'padding': f"{SPACING['xl']} {SPACING['lg']}",
    },

    'container_section': {
        'marginBottom': SPACING['section_margin'],
    },

    # Form Input Styles
    'input': {
        'padding': SPACING['input_padding'],
        'fontSize': TYPOGRAPHY['size_base'],
        'border': f"1px solid {COLORS['border_medium']}",
        'borderRadius': RADIUS['md'],
        'transition': TRANSITIONS['normal'],
        'width': '100%',
    },

    'input_group': {
        'marginBottom': SPACING['lg'],
    },

    'label': {
        'fontSize': TYPOGRAPHY['size_sm'],
        'fontWeight': TYPOGRAPHY['weight_medium'],
        'color': COLORS['text_primary'],
        'marginBottom': SPACING['xs'],
        'display': 'block',
    },

    # Tab Styles
    'tab': {
        'padding': f"{SPACING['md']} {SPACING['xl']}",
        'fontSize': TYPOGRAPHY['size_base'],
        'fontWeight': TYPOGRAPHY['weight_medium'],
        'cursor': 'pointer',
        'border': 'none',
        'borderBottom': '3px solid transparent',
        'transition': TRANSITIONS['normal'],
        'backgroundColor': 'transparent',
    },

    'tab_active': {
        'borderBottom': f"3px solid {COLORS['primary']}",
        'color': COLORS['primary'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
    },

    # Alert/Message Styles
    'alert_success': {
        'backgroundColor': COLORS['success_light'],
        'color': COLORS['success'],
        'padding': SPACING['lg'],
        'borderRadius': RADIUS['md'],
        'border': f"1px solid {COLORS['success']}",
        'marginBottom': SPACING['md'],
    },

    'alert_warning': {
        'backgroundColor': COLORS['warning_light'],
        'color': COLORS['warning'],
        'padding': SPACING['lg'],
        'borderRadius': RADIUS['md'],
        'border': f"1px solid {COLORS['warning']}",
        'marginBottom': SPACING['md'],
    },

    'alert_danger': {
        'backgroundColor': COLORS['danger_light'],
        'color': COLORS['danger'],
        'padding': SPACING['lg'],
        'borderRadius': RADIUS['md'],
        'border': f"1px solid {COLORS['danger']}",
        'marginBottom': SPACING['md'],
    },

    'alert_info': {
        'backgroundColor': COLORS['info_light'],
        'color': COLORS['info'],
        'padding': SPACING['lg'],
        'borderRadius': RADIUS['md'],
        'border': f"1px solid {COLORS['info']}",
        'marginBottom': SPACING['md'],
    },

    # Table Styles
    'table_header': {
        'backgroundColor': COLORS['primary'],
        'color': COLORS['white'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
        'textAlign': 'left',
    },

    'table_row_hover': {
        'backgroundColor': COLORS['gray_50'],
        'transition': TRANSITIONS['fast'],
    },

    # Status Badge Styles
    'badge_success': {
        'backgroundColor': COLORS['success_light'],
        'color': COLORS['success'],
        'padding': f"{SPACING['xs']} {SPACING['sm']}",
        'borderRadius': RADIUS['full'],
        'fontSize': TYPOGRAPHY['size_xs'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
        'display': 'inline-block',
    },

    'badge_warning': {
        'backgroundColor': COLORS['warning_light'],
        'color': COLORS['warning'],
        'padding': f"{SPACING['xs']} {SPACING['sm']}",
        'borderRadius': RADIUS['full'],
        'fontSize': TYPOGRAPHY['size_xs'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
        'display': 'inline-block',
    },

    'badge_danger': {
        'backgroundColor': COLORS['danger_light'],
        'color': COLORS['danger'],
        'padding': f"{SPACING['xs']} {SPACING['sm']}",
        'borderRadius': RADIUS['full'],
        'fontSize': TYPOGRAPHY['size_xs'],
        'fontWeight': TYPOGRAPHY['weight_semibold'],
        'display': 'inline-block',
    },

    # Loading/Spinner Styles
    'spinner_container': {
        'textAlign': 'center',
        'padding': SPACING['xxxl'],
    },

    'progress_bar': {
        'height': '8px',
        'backgroundColor': COLORS['gray_200'],
        'borderRadius': RADIUS['full'],
        'overflow': 'hidden',
    },

    'progress_fill': {
        'height': '100%',
        'backgroundColor': COLORS['primary'],
        'transition': 'width 0.3s ease-in-out',
    },

    # Modal Styles
    'modal_header': {
        'borderBottom': f"1px solid {COLORS['border_light']}",
        'paddingBottom': SPACING['md'],
        'marginBottom': SPACING['lg'],
        'fontSize': TYPOGRAPHY['size_xl'],
        'fontWeight': TYPOGRAPHY['weight_bold'],
    },

    'modal_footer': {
        'borderTop': f"1px solid {COLORS['border_light']}",
        'paddingTop': SPACING['md'],
        'marginTop': SPACING['lg'],
        'display': 'flex',
        'justifyContent': 'flex-end',
        'gap': SPACING['md'],
    },

    # Divider
    'divider': {
        'borderTop': f"1px solid {COLORS['border_light']}",
        'margin': f"{SPACING['xl']} 0",
    },

    # Help Text
    'help_text': {
        'fontSize': TYPOGRAPHY['size_sm'],
        'color': COLORS['text_secondary'],
        'marginTop': SPACING['xs'],
        'fontStyle': 'italic',
    },

    # Error Message
    'error_text': {
        'color': COLORS['danger'],
        'fontSize': TYPOGRAPHY['size_sm'],
        'marginTop': SPACING['xs'],
    },
}


def merge_styles(*style_dicts):
    """
    Merge multiple style dictionaries together.
    Later dictionaries override earlier ones.

    Usage:
        combined_style = merge_styles(STYLES['button_primary'], {'width': '200px'})
    """
    result = {}
    for style_dict in style_dicts:
        if style_dict:
            result.update(style_dict)
    return result
