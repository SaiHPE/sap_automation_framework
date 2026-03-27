"""
Application theme configuration for the Flet desktop GUI.
"""

import flet as ft
from flet.controls.theme import (
    ButtonTheme,
    CardTheme,
    DialogTheme,
    FilledButtonTheme,
    IconButtonTheme,
    NavigationRailTheme,
    OutlinedButtonTheme,
    ProgressIndicatorTheme,
    TextButtonTheme,
    TextTheme,
)

from src.gui import hpe_colors as hpe


def build_app_theme() -> ft.Theme:
    """Build the shared application theme."""
    base_text = TextTheme(
        headline_medium=ft.TextStyle(size=24, weight=ft.FontWeight.W_700, color=hpe.WHITE),
        headline_small=ft.TextStyle(size=20, weight=ft.FontWeight.W_600, color=hpe.WHITE),
        title_large=ft.TextStyle(size=18, weight=ft.FontWeight.W_600, color=hpe.WHITE),
        title_medium=ft.TextStyle(size=16, weight=ft.FontWeight.W_600, color=hpe.WHITE),
        body_large=ft.TextStyle(size=14, color=hpe.WHITE),
        body_medium=ft.TextStyle(size=13, color=hpe.WHITE),
        body_small=ft.TextStyle(size=12, color=hpe.TEXT_SECONDARY),
        label_large=ft.TextStyle(size=13, weight=ft.FontWeight.W_600, color=hpe.WHITE),
        label_medium=ft.TextStyle(size=12, weight=ft.FontWeight.W_500, color=hpe.TEXT_SECONDARY),
    )

    common_button_shape = ft.RoundedRectangleBorder(radius=12)
    primary_style = ft.ButtonStyle(
        bgcolor=hpe.HPE_GREEN,
        color=hpe.WHITE,
        shape=common_button_shape,
        padding=ft.Padding.symmetric(horizontal=18, vertical=14),
        text_style=ft.TextStyle(size=13, weight=ft.FontWeight.W_600),
    )
    secondary_style = ft.ButtonStyle(
        color=hpe.WHITE,
        side=ft.BorderSide(1, ft.Colors.with_opacity(0.18, hpe.WHITE)),
        shape=common_button_shape,
        padding=ft.Padding.symmetric(horizontal=18, vertical=14),
        text_style=ft.TextStyle(size=13, weight=ft.FontWeight.W_600),
    )
    tertiary_style = ft.ButtonStyle(
        color=hpe.TEXT_SECONDARY,
        shape=common_button_shape,
        padding=ft.Padding.symmetric(horizontal=10, vertical=10),
        text_style=ft.TextStyle(size=12, weight=ft.FontWeight.W_500),
    )

    return ft.Theme(
        use_material3=True,
        color_scheme=ft.ColorScheme(
            primary=hpe.HPE_GREEN,
            on_primary=hpe.WHITE,
            primary_container=hpe.JADE_GREEN,
            on_primary_container=hpe.WHITE,
            secondary=hpe.JADE_GREEN,
            on_secondary=hpe.WHITE,
            secondary_container=hpe.MINT_GREEN,
            tertiary=hpe.CYAN,
            error=hpe.ERROR,
            on_error=hpe.WHITE,
            surface=hpe.MIDNIGHT,
            on_surface=hpe.WHITE,
            on_surface_variant=hpe.SLATE,
            outline=hpe.CARBON,
            outline_variant=hpe.DARK_CARBON,
            shadow=hpe.BLACK,
        ),
        text_theme=base_text,
        primary_text_theme=base_text,
        scaffold_bgcolor=hpe.MIDNIGHT,
        canvas_color=hpe.MIDNIGHT,
        card_bgcolor=hpe.BG_SECONDARY,
        divider_color=ft.Colors.with_opacity(0.14, hpe.WHITE),
        splash_color=ft.Colors.with_opacity(0.08, hpe.WHITE),
        hover_color=ft.Colors.with_opacity(0.05, hpe.WHITE),
        hint_color=hpe.TEXT_MUTED,
        card_theme=CardTheme(
            color=hpe.BG_SECONDARY,
            elevation=0,
            shape=ft.RoundedRectangleBorder(radius=18),
        ),
        dialog_theme=DialogTheme(
            bgcolor=hpe.BG_SECONDARY,
            title_text_style=ft.TextStyle(size=18, weight=ft.FontWeight.W_600, color=hpe.WHITE),
            content_text_style=ft.TextStyle(size=13, color=hpe.TEXT_SECONDARY),
            actions_padding=ft.Padding.only(left=20, right=20, bottom=16),
            shape=ft.RoundedRectangleBorder(radius=18),
            barrier_color=ft.Colors.with_opacity(0.45, hpe.BLACK),
        ),
        button_theme=ButtonTheme(style=primary_style),
        filled_button_theme=FilledButtonTheme(style=primary_style),
        outlined_button_theme=OutlinedButtonTheme(style=secondary_style),
        text_button_theme=TextButtonTheme(style=tertiary_style),
        icon_button_theme=IconButtonTheme(
            style=ft.ButtonStyle(
                color=hpe.TEXT_SECONDARY,
                shape=ft.RoundedRectangleBorder(radius=10),
            )
        ),
        navigation_rail_theme=NavigationRailTheme(
            bgcolor=hpe.DARK_CARBON,
            indicator_color=ft.Colors.with_opacity(0.18, hpe.HPE_GREEN),
            selected_label_text_style=ft.TextStyle(
                size=12, weight=ft.FontWeight.W_600, color=hpe.WHITE
            ),
            unselected_label_text_style=ft.TextStyle(size=12, color=hpe.TEXT_SECONDARY),
            min_width=76,
            min_extended_width=228,
            group_alignment=-1.0,
            use_indicator=True,
        ),
        progress_indicator_theme=ProgressIndicatorTheme(
            color=hpe.HPE_GREEN,
            circular_track_color=ft.Colors.with_opacity(0.18, hpe.WHITE),
            stroke_width=2.5,
        ),
    )
