"""
Shared presentational helpers for the GUI.
"""

from typing import Callable, Optional

import flet as ft

from src.gui import hpe_colors as hpe


_STATUS_TONES = {
    "neutral": {"color": hpe.TEXT_SECONDARY, "icon": ft.Icons.INFO_OUTLINE},
    "info": {"color": hpe.CYAN, "icon": ft.Icons.INFO_OUTLINE},
    "success": {"color": hpe.HPE_GREEN, "icon": ft.Icons.CHECK_CIRCLE_OUTLINE},
    "warning": {"color": hpe.WARNING, "icon": ft.Icons.WARNING_AMBER_ROUNDED},
    "error": {"color": hpe.ERROR, "icon": ft.Icons.ERROR_OUTLINE},
}


class InlineStatus(ft.Container):
    """Compact inline status surface for local feedback."""

    def __init__(self, message: str = "", tone: str = "neutral"):
        self.icon = ft.Icon(ft.Icons.INFO_OUTLINE, size=16)
        self.text = ft.Text(size=12)
        super().__init__(
            content=ft.Row(
                [self.icon, self.text],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            visible=False,
        )
        self.set_state(message, tone)

    def set_state(self, message: str, tone: str = "neutral"):
        """Update the surface style and text."""
        palette = _STATUS_TONES.get(tone, _STATUS_TONES["neutral"])
        self.icon.icon = palette["icon"]
        self.icon.color = palette["color"]
        self.text.value = message
        self.text.color = palette["color"]
        self.bgcolor = ft.Colors.with_opacity(0.12, palette["color"])
        self.border = ft.border.all(1, ft.Colors.with_opacity(0.16, palette["color"]))
        self.visible = bool(message)


class MetricTile(ft.Container):
    """Compact dashboard metric tile with an accent state."""

    def __init__(
        self,
        title: str,
        value: str = "",
        detail: str = "",
        icon: str = ft.Icons.INFO_OUTLINE,
        accent: str = hpe.HPE_GREEN,
    ):
        self.title_text = ft.Text(
            title.upper(), size=10, weight=ft.FontWeight.W_600, color=hpe.TEXT_MUTED
        )
        self.value_text = ft.Text(
            size=18, weight=ft.FontWeight.W_700, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS
        )
        self.detail_text = ft.Text(
            size=11, color=hpe.TEXT_SECONDARY, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS
        )
        self.icon = ft.Icon(icon, size=18)
        self.icon_container = ft.Container(
            content=self.icon,
            padding=ft.Padding.all(8),
            border_radius=12,
        )
        self.accent_bar = ft.Container(height=3, border_radius=999)

        super().__init__(
            content=ft.Column(
                [
                    self.accent_bar,
                    ft.Row(
                        [self.icon_container, self.title_text],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    self.value_text,
                    self.detail_text,
                ],
                spacing=10,
                tight=True,
            ),
            padding=ft.Padding.all(16),
            border_radius=18,
            bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
            border=ft.border.all(1, ft.Colors.with_opacity(0.10, hpe.WHITE)),
        )

        self.set_state(value=value, detail=detail, accent=accent, icon=icon)

    def set_state(
        self,
        value: str,
        detail: str = "",
        accent: Optional[str] = None,
        icon: Optional[str] = None,
    ):
        """Update the metric value and accent styling."""
        accent_color = accent or self.icon.color or hpe.HPE_GREEN
        if icon:
            self.icon.icon = icon
        self.icon.color = accent_color
        self.icon_container.bgcolor = ft.Colors.with_opacity(0.10, accent_color)
        self.icon_container.border = ft.border.all(1, ft.Colors.with_opacity(0.14, accent_color))
        self.accent_bar.bgcolor = accent_color
        self.value_text.value = value
        self.detail_text.value = detail


def apply_panel_style(
    container: ft.Container, padding: int = 20, expand: bool = False
) -> ft.Container:
    """Apply the standard card-like section styling."""
    container.padding = ft.Padding.all(padding)
    container.bgcolor = ft.Colors.with_opacity(0.05, hpe.WHITE)
    container.border_radius = 18
    container.border = ft.border.all(1, ft.Colors.with_opacity(0.12, hpe.WHITE))
    container.expand = expand
    return container


def build_section_header(
    title: str, subtitle: str = "", actions: Optional[list] = None
) -> ft.Control:
    """Create a consistent section header."""
    title_column = ft.Column(
        [
            ft.Text(title, size=18, weight=ft.FontWeight.W_600),
            ft.Text(subtitle, size=12, color=hpe.TEXT_SECONDARY, visible=bool(subtitle)),
        ],
        spacing=4,
        expand=True,
    )
    return ft.Row(
        [title_column, *(actions or [])],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def build_empty_state(icon: str, title: str, message: str) -> ft.Control:
    """Create a reusable empty-state control."""
    return ft.Container(
        content=ft.Column(
            [
                ft.Icon(icon, size=34, color=hpe.TEXT_MUTED),
                ft.Text(title, size=14, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.CENTER),
                ft.Text(
                    message,
                    size=12,
                    color=hpe.TEXT_SECONDARY,
                    text_align=ft.TextAlign.CENTER,
                ),
            ],
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        padding=ft.Padding.symmetric(horizontal=20, vertical=24),
        alignment=ft.Alignment(0, 0),
    )


def build_meta_chip(
    text: str, color: str = hpe.TEXT_SECONDARY, icon: Optional[str] = None
) -> ft.Control:
    """Create a lightweight metadata chip used in cards and lists."""
    controls = []
    if icon:
        controls.append(ft.Icon(icon, size=12, color=color))
    controls.append(
        ft.Text(
            text,
            size=10,
            color=color,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
            no_wrap=True,
        )
    )
    return ft.Container(
        content=ft.Row(
            controls, spacing=6, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER
        ),
        padding=ft.Padding.symmetric(horizontal=8, vertical=5),
        border_radius=999,
        bgcolor=ft.Colors.with_opacity(0.10, color),
        border=ft.border.all(1, ft.Colors.with_opacity(0.14, color)),
    )


def build_action_content(
    icon: str,
    label: str,
    *,
    busy: bool = False,
    busy_label: Optional[str] = None,
) -> ft.Control:
    """Create consistent button content for idle and busy states."""
    if busy:
        return ft.Row(
            [
                ft.ProgressRing(width=16, height=16, stroke_width=2, color=hpe.WHITE),
                ft.Text(busy_label or label, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            ],
            spacing=8,
            tight=True,
        )

    return ft.Row(
        [
            ft.Icon(icon, size=18),
            ft.Text(label, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
        ],
        spacing=6,
        tight=True,
    )


def set_action_button_busy(
    button,
    *,
    busy: bool,
    icon: str,
    label: str,
    busy_label: Optional[str] = None,
):
    """Swap a button between its idle and busy visual states."""
    button.content = build_action_content(
        icon,
        label,
        busy=busy,
        busy_label=busy_label,
    )
    button.disabled = busy


def show_confirm_dialog(
    page: ft.Page,
    title: str,
    message: str,
    on_confirm: Callable[[], None],
    confirm_text: str = "Delete",
    extra_content: Optional[ft.Control] = None,
):
    """Display a standard confirmation dialog."""

    def handle_confirm(e):
        dialog.open = False
        page.update()
        on_confirm()

    def handle_cancel(e):
        dialog.open = False
        page.update()

    content_controls = [ft.Text(message)]
    if extra_content is not None:
        content_controls.append(extra_content)

    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text(title),
        content=ft.Column(content_controls, tight=True, spacing=12),
        actions=[
            ft.TextButton("Cancel", on_click=handle_cancel),
            ft.OutlinedButton(confirm_text, on_click=handle_confirm),
        ],
    )
    page.overlay.append(dialog)
    dialog.open = True
    page.update()
