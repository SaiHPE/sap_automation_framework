"""
HPE Brand Colors for SAP Automation GUI.
Based on HPE Brand Guidelines color palette.
"""

# =============================================================================
# PRIMARY COLORS
# =============================================================================
WHITE = "#FFFFFF"
BLACK = "#000000"
MIDNIGHT = "#292D3A"  # Dark background primary
HPE_GREEN = "#01A982"  # Signature brand color

# =============================================================================
# SECONDARY COLORS
# =============================================================================
JADE_GREEN = "#05CC93"
MINT_GREEN = "#00E0AF"
CYAN = "#62E5F6"
BLUE = "#0070F8"
PURPLE = "#7764FC"

# =============================================================================
# NEUTRALS
# =============================================================================
LIGHT_CLOUD = "#F7F7F7"
CLOUD = "#E6E8E9"
DARK_CLOUD = "#D4D8DB"
SLATE = "#B1B9BE"
LIGHT_CARBON = "#7D8A92"
CARBON = "#535C66"
DARK_CARBON = "#3E4550"
CHARCOAL = "#111212"

# =============================================================================
# SEMANTIC COLORS (mapped to HPE palette)
# =============================================================================
SUCCESS = HPE_GREEN
SUCCESS_LIGHT = JADE_GREEN
ERROR = "#FF4040"  # HPE doesn't define red, using accessible red
WARNING = "#FFBC44"  # Warm amber for warnings
INFO = BLUE

# =============================================================================
# UI ELEMENT COLORS (dark theme)
# =============================================================================
BG_PRIMARY = MIDNIGHT  # Main background
BG_SECONDARY = DARK_CARBON  # Cards, panels
BG_TERTIARY = CARBON  # Elevated elements
TEXT_PRIMARY = WHITE
TEXT_SECONDARY = SLATE
TEXT_MUTED = LIGHT_CARBON
BORDER = DARK_CARBON
BORDER_LIGHT = CARBON

# =============================================================================
# BUTTON COLORS
# =============================================================================
BTN_PRIMARY_BG = HPE_GREEN
BTN_PRIMARY_TEXT = WHITE
BTN_SECONDARY_BG = DARK_CARBON
BTN_SECONDARY_TEXT = WHITE
BTN_DANGER_BG = ERROR
BTN_DANGER_TEXT = WHITE
