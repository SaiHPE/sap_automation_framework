"""Layout helpers for the declarative Flet desktop shell."""

import flet as ft


MIN_WINDOW_WIDTH = 900
MIN_WINDOW_HEIGHT = 650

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
    return int(page.width or page.window.width or MIN_WINDOW_WIDTH)


def navigation_rail_settings(width: int) -> dict:
    if width >= 1400:
        return {
            "extended": True,
            "label_type": ft.NavigationRailLabelType.NONE,
            "min_width": 76,
            "min_extended_width": 228,
        }
    if width >= 1100:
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
