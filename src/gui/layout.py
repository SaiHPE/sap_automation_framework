"""
Desktop layout helpers for the Flet GUI.
"""

import flet as ft


MIN_WINDOW_WIDTH = 900
MIN_WINDOW_HEIGHT = 650

DESKTOP_BREAKPOINTS = {
    "sm": 0,
    "md": 1100,
    "lg": 1400,
}

DESKTOP_SPACING = {
    "sm": 16,
    "md": 18,
    "lg": 22,
}

DASHBOARD_BREAKPOINTS = {
    ft.ResponsiveRowBreakpoint.XS: 0,
    ft.ResponsiveRowBreakpoint.MD: 1260,
    ft.ResponsiveRowBreakpoint.LG: 1520,
    ft.ResponsiveRowBreakpoint.XL: 1880,
}

DASHBOARD_SPACING = {
    ft.ResponsiveRowBreakpoint.XS: 16,
    ft.ResponsiveRowBreakpoint.MD: 18,
    ft.ResponsiveRowBreakpoint.LG: 20,
    ft.ResponsiveRowBreakpoint.XL: 24,
}


def viewport_width(page: ft.Page) -> int:
    """Return the current effective page width."""
    return int(page.width or page.window.width or MIN_WINDOW_WIDTH)


def desktop_band(width: int) -> str:
    """Map a page width to the supported desktop bands."""
    if width >= DESKTOP_BREAKPOINTS["lg"]:
        return "wide"
    if width >= DESKTOP_BREAKPOINTS["md"]:
        return "standard"
    return "compact"


def navigation_rail_settings(width: int) -> dict:
    """Return the navigation rail configuration for a desktop width."""
    band = desktop_band(width)
    if band == "wide":
        return {
            "extended": True,
            "label_type": ft.NavigationRailLabelType.NONE,
            "min_width": 76,
            "min_extended_width": 228,
        }
    if band == "standard":
        return {
            "extended": False,
            "label_type": ft.NavigationRailLabelType.SELECTED,
            "min_width": 86,
            "min_extended_width": 228,
        }
    return {
        "extended": False,
        "label_type": ft.NavigationRailLabelType.NONE,
        "min_width": 64,
        "min_extended_width": 228,
    }
