"""Pure presentational helpers for the declarative Flet UI."""

from __future__ import annotations

from datetime import datetime

import flet as ft

from src.domain.models import FileRecord, OperationState
from src.presentation.flet import colors as hpe


def tone_color(tone: str) -> str:
    palette = {
        "neutral": hpe.TEXT_SECONDARY,
        "info": hpe.CYAN,
        "success": hpe.HPE_GREEN,
        "warning": hpe.WARNING,
        "error": hpe.ERROR,
    }
    return palette.get(tone, hpe.TEXT_SECONDARY)


def status_surface(operation: OperationState) -> ft.Control:
    if not operation.message:
        return ft.Container(visible=False)
    tone = operation.status if operation.status in {"success", "error"} else "info"
    if operation.status == "idle":
        tone = "neutral"
    color = tone_color(tone)
    leading = (
        ft.ProgressRing(width=14, height=14, stroke_width=2, color=color)
        if operation.status in {"validating", "running"}
        else ft.Icon(ft.Icons.INFO_OUTLINE, size=16, color=color)
    )
    return ft.Container(
        content=ft.Row(
            [
                leading,
                ft.Column(
                    [
                        ft.Text(operation.message, size=12, color=color),
                        ft.Text(
                            operation.detail,
                            size=11,
                            color=hpe.TEXT_SECONDARY,
                            visible=bool(operation.detail),
                        ),
                    ],
                    spacing=2,
                    tight=True,
                    expand=True,
                ),
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
        border_radius=12,
        bgcolor=ft.Colors.with_opacity(0.12, color),
        border=ft.border.all(1, ft.Colors.with_opacity(0.16, color)),
        visible=True,
    )


def section_header(
    title: str, subtitle: str = "", actions: list[ft.Control] | None = None
) -> ft.Control:
    return ft.Row(
        [
            ft.Column(
                [
                    ft.Text(title, size=18, weight=ft.FontWeight.W_600),
                    ft.Text(
                        subtitle,
                        size=12,
                        color=hpe.TEXT_SECONDARY,
                        visible=bool(subtitle),
                    ),
                ],
                spacing=4,
                expand=True,
                tight=True,
            ),
            *(actions or []),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def section_card(content: ft.Control, *, padding: int = 18, expand: bool = False) -> ft.Container:
    return ft.Container(
        content=content,
        padding=ft.Padding.all(padding),
        bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
        border_radius=18,
        border=ft.border.all(1, ft.Colors.with_opacity(0.12, hpe.WHITE)),
        expand=expand,
    )


def empty_state(icon: ft.IconData, title: str, message: str) -> ft.Control:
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


def meta_chip(
    text: str,
    color: str = hpe.TEXT_SECONDARY,
    icon: ft.IconData | None = None,
) -> ft.Control:
    controls: list[ft.Control] = []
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


def busy_button_content(
    icon: ft.IconData,
    label: str,
    *,
    busy: bool,
    busy_label: str = "Working...",
) -> ft.Control:
    if busy:
        return ft.Row(
            [
                ft.ProgressRing(width=16, height=16, stroke_width=2, color=hpe.WHITE),
                ft.Text(busy_label),
            ],
            spacing=8,
            tight=True,
        )
    return ft.Row([ft.Icon(icon, size=18), ft.Text(label)], spacing=6, tight=True)


def shell_status_bar(message: str, tone: str) -> ft.Control:
    color = tone_color(tone)
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.INFO_OUTLINE, size=16, color=color),
                ft.Text(message, size=12, color=color, expand=True),
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
        bgcolor=hpe.CHARCOAL,
        border=ft.border.only(top=ft.BorderSide(1, ft.Colors.with_opacity(0.08, hpe.WHITE))),
    )


def stat_tile(
    title: str,
    value: str,
    detail: str,
    *,
    icon: ft.IconData,
    accent: str,
) -> ft.Control:
    return ft.Container(
        content=ft.Column(
            [
                ft.Container(height=3, border_radius=999, bgcolor=accent),
                ft.Row(
                    [
                        ft.Container(
                            content=ft.Icon(icon, size=18, color=accent),
                            padding=ft.Padding.all(8),
                            border_radius=12,
                            bgcolor=ft.Colors.with_opacity(0.10, accent),
                            border=ft.border.all(1, ft.Colors.with_opacity(0.14, accent)),
                        ),
                        ft.Text(
                            title.upper(), size=10, weight=ft.FontWeight.W_600, color=hpe.TEXT_MUTED
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(value, size=18, weight=ft.FontWeight.W_700),
                ft.Text(detail, size=11, color=hpe.TEXT_SECONDARY),
            ],
            spacing=10,
            tight=True,
        ),
        padding=ft.Padding.all(16),
        border_radius=18,
        bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
        border=ft.border.all(1, ft.Colors.with_opacity(0.10, hpe.WHITE)),
    )


def format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.1f} MB"


def format_timestamp(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M")


def file_kind_style(item: FileRecord) -> tuple[ft.IconData, str]:
    if item.category == "excel":
        return ft.Icons.TABLE_CHART, hpe.HPE_GREEN
    if item.category == "pdf":
        return ft.Icons.PICTURE_AS_PDF, hpe.ERROR
    return ft.Icons.IMAGE, hpe.CYAN


def blocking_overlay(operation: OperationState) -> ft.Control:
    visible = operation.status in {"validating", "running"} and operation.is_blocking
    return ft.Container(
        visible=visible,
        expand=True,
        bgcolor=ft.Colors.with_opacity(0.12, hpe.BLACK),
        alignment=ft.Alignment(0, 0),
        content=ft.Container(
            visible=visible,
            padding=ft.Padding.symmetric(horizontal=18, vertical=16),
            border_radius=16,
            bgcolor=hpe.DARK_CARBON,
            border=ft.border.all(1, ft.Colors.with_opacity(0.12, hpe.WHITE)),
            content=ft.Row(
                [
                    ft.ProgressRing(width=18, height=18, stroke_width=2, color=hpe.HPE_GREEN),
                    ft.Text(operation.message or "Working...", size=13),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ),
    )
