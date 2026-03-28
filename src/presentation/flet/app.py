"""Declarative Flet app shell for SAP Automation."""

from __future__ import annotations

import atexit
from pathlib import Path

import flet as ft

from src.domain.models import (
    LOGIN_STRATEGY_PROMPT_PASSWORD,
    LOGIN_STRATEGY_STORED_PASSWORD,
    OperationState,
)
from src.domain.transactions import SUPPORTED_TRANSACTIONS
from src.infrastructure.factory import create_application
from src.presentation.flet import colors as hpe
from src.presentation.flet.layout import (
    DASHBOARD_BREAKPOINTS,
    DASHBOARD_SPACING,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    navigation_rail_settings,
    viewport_width,
)
from src.presentation.flet.runtime import FletRuntime
from src.presentation.flet.theme import build_app_theme
from src.presentation.flet.widgets import (
    blocking_overlay,
    busy_button_content,
    empty_state,
    file_kind_style,
    format_size,
    format_timestamp,
    meta_chip,
    section_card,
    section_header,
    shell_status_bar,
    stat_tile,
    status_surface,
)
from src.utils.audit import audit_event
from src.utils.constants import APP_TITLE, APP_VERSION
from src.utils.logging_config import setup_logging

logger = setup_logging(__name__, console=True)


def _audit_shutdown():
    audit_event("app_stop", "success")


atexit.register(_audit_shutdown)


@ft.component
def ProfileCard(profile, selected: bool, on_select):
    return ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Text(profile.name, size=14, weight=ft.FontWeight.W_600, expand=True),
                        ft.Icon(
                            ft.Icons.CHECK_CIRCLE,
                            size=16,
                            color=hpe.HPE_GREEN,
                            visible=selected,
                        ),
                    ],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(
                    f"{profile.connection_name} | {profile.username}",
                    size=12,
                    color=hpe.TEXT_SECONDARY,
                ),
                ft.Text(
                    profile.login_strategy.replace("_", " "),
                    size=11,
                    color=hpe.CYAN,
                ),
            ],
            spacing=5,
        ),
        padding=ft.Padding.all(14),
        border_radius=16,
        bgcolor=ft.Colors.with_opacity(
            0.12 if selected else 0.05, hpe.HPE_GREEN if selected else hpe.WHITE
        ),
        border=ft.border.all(
            1, ft.Colors.with_opacity(0.24, hpe.HPE_GREEN if selected else hpe.WHITE)
        ),
        on_click=lambda _: on_select(profile.id),
    )


MemoProfileCard = ft.memo(ProfileCard)


@ft.component
def BatchCard(batch, selected: bool, next_run: str, profile_name: str, on_select):
    return ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Text(batch.name, size=14, weight=ft.FontWeight.W_600, expand=True),
                        ft.Icon(
                            ft.Icons.CHECK_CIRCLE,
                            size=16,
                            color=hpe.HPE_GREEN,
                            visible=selected,
                        ),
                    ],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(
                    f"{profile_name} | {len(batch.transactions)} transaction(s)",
                    size=12,
                    color=hpe.TEXT_SECONDARY,
                ),
                ft.Text(f"Next run: {next_run}", size=11, color=hpe.CYAN),
            ],
            spacing=5,
        ),
        padding=ft.Padding.all(14),
        border_radius=16,
        bgcolor=ft.Colors.with_opacity(
            0.12 if selected else 0.05, hpe.HPE_GREEN if selected else hpe.WHITE
        ),
        border=ft.border.all(
            1, ft.Colors.with_opacity(0.24, hpe.HPE_GREEN if selected else hpe.WHITE)
        ),
        on_click=lambda _: on_select(batch.id),
    )


MemoBatchCard = ft.memo(BatchCard)


@ft.component
def FileRow(item, on_open, on_delete):
    icon, color = file_kind_style(item)
    metadata = ft.Row(
        [
            meta_chip(item.kind, color=color, icon=icon),
            meta_chip(
                format_size(item.size_bytes), color=hpe.TEXT_SECONDARY, icon=ft.Icons.STORAGE
            ),
            meta_chip(
                format_timestamp(item.modified_at),
                color=hpe.TEXT_SECONDARY,
                icon=ft.Icons.SCHEDULE,
            ),
        ],
        spacing=8,
        wrap=True,
        run_spacing=8,
    )
    return ft.Container(
        content=ft.ResponsiveRow(
            [
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Container(
                                content=ft.Icon(icon, color=color, size=18),
                                padding=ft.Padding.all(10),
                                border_radius=12,
                                bgcolor=ft.Colors.with_opacity(0.10, color),
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        item.path.name,
                                        size=12,
                                        weight=ft.FontWeight.W_600,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                        tooltip=item.path.name,
                                    ),
                                    metadata,
                                ],
                                spacing=6,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    col={ft.ResponsiveRowBreakpoint.XS: 12, ft.ResponsiveRowBreakpoint.LG: 8},
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.TextButton(
                                "Open",
                                icon=ft.Icons.OPEN_IN_NEW,
                                on_click=lambda _: on_open(str(item.path)),
                            ),
                            ft.TextButton(
                                "Delete",
                                icon=ft.Icons.DELETE_OUTLINE,
                                on_click=lambda _: on_delete(str(item.path)),
                            ),
                        ],
                        spacing=6,
                        wrap=True,
                        alignment=ft.MainAxisAlignment.END,
                    ),
                    col={ft.ResponsiveRowBreakpoint.XS: 12, ft.ResponsiveRowBreakpoint.LG: 4},
                ),
            ],
            columns=12,
            breakpoints=DASHBOARD_BREAKPOINTS,
            spacing={ft.ResponsiveRowBreakpoint.XS: 10, ft.ResponsiveRowBreakpoint.LG: 14},
            run_spacing=10,
        ),
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        border_radius=16,
        bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
        border=ft.border.all(1, ft.Colors.with_opacity(0.10, hpe.WHITE)),
    )


MemoFileRow = ft.memo(FileRow)


@ft.component
def HistoryRow(entry, on_delete):
    status_color = hpe.HPE_GREEN if entry.status == "Success" else hpe.ERROR
    status_icon = ft.Icons.CHECK_CIRCLE if entry.status == "Success" else ft.Icons.ERROR_OUTLINE
    details = (
        entry.error
        if entry.status == "Error"
        else "Managed outputs available"
        if entry.excel or entry.screenshot or entry.pdf
        else "No managed outputs"
    )
    outputs: list[ft.Control] = []
    if entry.excel:
        outputs.append(meta_chip("Excel", color=hpe.HPE_GREEN, icon=ft.Icons.TABLE_CHART))
    if entry.screenshot:
        outputs.append(
            meta_chip("Screenshot", color=hpe.CYAN, icon=ft.Icons.PHOTO_LIBRARY_OUTLINED)
        )
    if entry.pdf:
        outputs.append(meta_chip("PDF", color=hpe.ERROR, icon=ft.Icons.PICTURE_AS_PDF))

    return ft.Container(
        content=ft.ResponsiveRow(
            [
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Container(
                                content=ft.Icon(status_icon, color=status_color, size=18),
                                padding=ft.Padding.all(10),
                                border_radius=12,
                                bgcolor=ft.Colors.with_opacity(0.10, status_color),
                            ),
                            ft.Column(
                                [
                                    ft.Row(
                                        [
                                            ft.Text(
                                                entry.transaction,
                                                size=12,
                                                weight=ft.FontWeight.W_700,
                                            ),
                                            ft.Container(
                                                content=ft.Text(
                                                    entry.status, size=10, color=status_color
                                                ),
                                                padding=ft.Padding.symmetric(
                                                    horizontal=8, vertical=4
                                                ),
                                                border_radius=999,
                                                bgcolor=ft.Colors.with_opacity(0.10, status_color),
                                            ),
                                        ],
                                        spacing=8,
                                        wrap=True,
                                    ),
                                    ft.Row(
                                        [
                                            meta_chip(
                                                entry.timestamp.replace("T", " ")[:16],
                                                color=hpe.TEXT_SECONDARY,
                                                icon=ft.Icons.SCHEDULE,
                                            ),
                                            *outputs,
                                        ],
                                        spacing=8,
                                        wrap=True,
                                        run_spacing=8,
                                    ),
                                    ft.Text(
                                        details,
                                        size=11,
                                        color=hpe.TEXT_SECONDARY,
                                        max_lines=2,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                        tooltip=details if entry.status == "Error" else None,
                                    ),
                                ],
                                spacing=6,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    col={ft.ResponsiveRowBreakpoint.XS: 12, ft.ResponsiveRowBreakpoint.LG: 9},
                ),
                ft.Container(
                    content=ft.Row(
                        [
                            ft.TextButton(
                                "Delete",
                                icon=ft.Icons.DELETE_OUTLINE,
                                on_click=lambda _: on_delete(entry.id),
                            )
                        ],
                        alignment=ft.MainAxisAlignment.END,
                    ),
                    col={ft.ResponsiveRowBreakpoint.XS: 12, ft.ResponsiveRowBreakpoint.LG: 3},
                ),
            ],
            columns=12,
            breakpoints=DASHBOARD_BREAKPOINTS,
            spacing={ft.ResponsiveRowBreakpoint.XS: 10, ft.ResponsiveRowBreakpoint.LG: 14},
            run_spacing=10,
        ),
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        border_radius=16,
        bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
        border=ft.border.all(1, ft.Colors.with_opacity(0.10, hpe.WHITE)),
    )


MemoHistoryRow = ft.memo(HistoryRow)


def _connection_button_label(store) -> tuple[str, bool]:
    if not (store.selected_profile_id or store.draft.id):
        return "Save profile to connect", True
    if store.dirty:
        return "Save changes to connect", True
    strategy = store.draft.login_strategy
    if strategy == LOGIN_STRATEGY_PROMPT_PASSWORD and not store.prompt_password:
        return "Enter password to connect", True
    if strategy == LOGIN_STRATEGY_STORED_PASSWORD:
        if not store.credential_status.available:
            return "Stored password unavailable", True
        if not store.credential_status.has_password:
            return "Add stored password", True
    return "Connect", False


def _profile_name_map(profiles) -> dict[str, str]:
    return {item.id: item.name for item in profiles}


def _handle_system_change(runtime: FletRuntime, store, connection_id: str) -> None:
    connection = next(
        (item for item in store.sap_connections if item["id"] == connection_id),
        None,
    )
    if not connection:
        runtime.update_profile_field("connection_id", "")
        runtime.update_profile_field("connection_name", "")
        runtime.update_profile_field("sid", "")
        runtime.update_profile_field("server", "")
        return
    runtime.update_profile_field("connection_id", connection["id"])
    runtime.update_profile_field("connection_name", connection["name"])
    runtime.update_profile_field("sid", connection.get("sid", ""))
    runtime.update_profile_field("server", connection.get("server", ""))


@ft.component
def ConnectionPanel(runtime: FletRuntime, store):
    select_profile = ft.use_callback(
        lambda profile_id: runtime.select_profile(profile_id), [runtime]
    )
    button_label, connect_disabled = _connection_button_label(store)
    selected_connection = next(
        (item for item in store.sap_connections if item["id"] == store.draft.connection_id),
        None,
    )
    guidance = {
        "existing_session": (
            "This profile only attaches to an already logged-in SAP session "
            "that matches the system and username."
        ),
        "prompt_password": (
            "Enter a password for this connection attempt. It is never saved to disk."
        ),
        "stored_password": "This profile uses a password stored in Windows Credential Manager.",
    }.get(store.draft.login_strategy, "")

    profile_rows = ft.use_memo(
        lambda: [
            MemoProfileCard(
                profile=item,
                selected=item.id == store.selected_profile_id,
                on_select=select_profile,
                key=item.id,
            )
            for item in store.profiles
        ],
        [
            tuple(
                (
                    item.id,
                    item.name,
                    item.connection_name,
                    item.username,
                    item.login_strategy,
                )
                for item in store.profiles
            ),
            store.selected_profile_id,
        ],
    )

    left = section_card(
        ft.Column(
            [
                section_header(
                    "Saved Profiles",
                    "Profiles define the target system, user, and login strategy.",
                    actions=[
                        ft.ElevatedButton(
                            content=ft.Row(
                                [ft.Icon(ft.Icons.ADD, size=18), ft.Text("New Profile")],
                                spacing=6,
                                tight=True,
                            ),
                            on_click=lambda _: runtime.new_profile(),
                            style=ft.ButtonStyle(
                                bgcolor=hpe.BLUE,
                                color=hpe.WHITE,
                                shape=ft.RoundedRectangleBorder(radius=12),
                            ),
                        )
                    ],
                ),
                ft.Column(
                    profile_rows
                    or [
                        empty_state(
                            ft.Icons.BOOKMARK_BORDER,
                            "No saved profiles",
                            "Create a profile to lock a system, user, and login strategy together.",
                        )
                    ],
                    spacing=10,
                    tight=True,
                ),
            ],
            spacing=16,
            tight=True,
        ),
        padding=18,
    )

    right_body = ft.Column(
        [
            section_header(
                "Profile Editor",
                (
                    "Save the profile first, then connect using "
                    "the exact execution strategy it defines."
                ),
                actions=[
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Icon(
                                    ft.Icons.CIRCLE,
                                    size=12,
                                    color=hpe.HPE_GREEN
                                    if store.execution_context.sap_connected
                                    else hpe.ERROR,
                                ),
                                ft.Text(
                                    f"Connected as {store.execution_context.current_user}"
                                    if store.execution_context.sap_connected
                                    else "Disconnected",
                                    size=12,
                                    color=hpe.HPE_GREEN
                                    if store.execution_context.sap_connected
                                    else hpe.ERROR,
                                ),
                            ],
                            spacing=8,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                        border_radius=999,
                        bgcolor=ft.Colors.with_opacity(
                            0.12,
                            hpe.HPE_GREEN if store.execution_context.sap_connected else hpe.ERROR,
                        ),
                        border=ft.border.all(
                            1,
                            ft.Colors.with_opacity(
                                0.18,
                                hpe.HPE_GREEN
                                if store.execution_context.sap_connected
                                else hpe.ERROR,
                            ),
                        ),
                    )
                ],
            ),
            ft.Text(
                (
                    f"System: {selected_connection['name']} | "
                    f"SID: {selected_connection.get('sid', '')} | "
                    f"Host: {selected_connection.get('server', 'Unknown')}"
                    if selected_connection
                    else "Select an SAP system for this profile."
                ),
                size=12,
                color=hpe.TEXT_SECONDARY,
            ),
            ft.ResponsiveRow(
                [
                    ft.Container(
                        content=ft.TextField(
                            label="Profile Name",
                            value=store.draft.name,
                            on_change=lambda e: runtime.update_profile_field(
                                "name", e.control.value
                            ),
                        ),
                        col={"sm": 12, "md": 6},
                    ),
                    ft.Container(
                        content=ft.Dropdown(
                            label="SAP System",
                            value=store.draft.connection_id or None,
                            options=[
                                ft.DropdownOption(
                                    key=item["id"],
                                    text=f"{item['name']} ({item['sid']})",
                                )
                                for item in store.sap_connections
                            ],
                            on_select=lambda e: _handle_system_change(
                                runtime, store, e.control.value
                            ),
                        ),
                        col={"sm": 12, "md": 6},
                    ),
                    ft.Container(
                        content=ft.TextField(
                            label="Client",
                            value=store.draft.client,
                            on_change=lambda e: runtime.update_profile_field(
                                "client", e.control.value
                            ),
                        ),
                        col={"sm": 6, "md": 3},
                    ),
                    ft.Container(
                        content=ft.TextField(
                            label="Language",
                            value=store.draft.language,
                            on_change=lambda e: runtime.update_profile_field(
                                "language", e.control.value
                            ),
                        ),
                        col={"sm": 6, "md": 3},
                    ),
                    ft.Container(
                        content=ft.TextField(
                            label="Username",
                            value=store.draft.username,
                            on_change=lambda e: runtime.update_profile_field(
                                "username", e.control.value
                            ),
                        ),
                        col={"sm": 12, "md": 6},
                    ),
                    ft.Container(
                        content=ft.Dropdown(
                            label="Login Strategy",
                            value=store.draft.login_strategy,
                            options=[
                                ft.DropdownOption(
                                    key="existing_session", text="Existing SAP Session"
                                ),
                                ft.DropdownOption(
                                    key="prompt_password", text="Prompt for Password"
                                ),
                                ft.DropdownOption(
                                    key="stored_password", text="Use Stored Password"
                                ),
                            ],
                            on_select=lambda e: runtime.update_profile_field(
                                "login_strategy", e.control.value
                            ),
                        ),
                        col={"sm": 12, "md": 6},
                    ),
                    ft.Container(
                        content=ft.TextField(
                            label="Password for next connect",
                            password=True,
                            can_reveal_password=True,
                            value=store.prompt_password,
                            visible=store.draft.login_strategy == LOGIN_STRATEGY_PROMPT_PASSWORD,
                            on_change=lambda e: setattr(store, "prompt_password", e.control.value),
                        ),
                        col={"sm": 12, "md": 6},
                    ),
                ],
                columns=12,
                spacing=14,
                run_spacing=14,
            ),
            ft.Text(guidance, size=12, color=hpe.TEXT_SECONDARY),
            ft.Container(
                visible=store.draft.login_strategy == LOGIN_STRATEGY_STORED_PASSWORD,
                content=ft.Column(
                    [
                        status_surface(OperationState.idle(store.credential_status.message)),
                        ft.ResponsiveRow(
                            [
                                ft.Container(
                                    content=ft.TextField(
                                        label="Set or replace stored password",
                                        password=True,
                                        can_reveal_password=True,
                                        value=store.stored_password_input,
                                        on_change=lambda e: setattr(
                                            store, "stored_password_input", e.control.value
                                        ),
                                    ),
                                    col={
                                        ft.ResponsiveRowBreakpoint.XS: 12,
                                        ft.ResponsiveRowBreakpoint.MD: 6,
                                    },
                                ),
                                ft.Container(
                                    content=ft.OutlinedButton(
                                        "Save Password",
                                        icon=ft.Icons.KEY_OUTLINED,
                                        on_click=lambda _: runtime.set_stored_password(),
                                        width=170,
                                    ),
                                    col={
                                        ft.ResponsiveRowBreakpoint.XS: 12,
                                        ft.ResponsiveRowBreakpoint.MD: 3,
                                    },
                                ),
                                ft.Container(
                                    content=ft.TextButton(
                                        "Delete Stored Password",
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        on_click=lambda _: runtime.delete_stored_password(),
                                        visible=store.credential_status.has_password,
                                    ),
                                    col={
                                        ft.ResponsiveRowBreakpoint.XS: 12,
                                        ft.ResponsiveRowBreakpoint.MD: 3,
                                    },
                                ),
                            ],
                            columns=12,
                            breakpoints=DASHBOARD_BREAKPOINTS,
                            spacing={
                                ft.ResponsiveRowBreakpoint.XS: 10,
                                ft.ResponsiveRowBreakpoint.MD: 12,
                            },
                            run_spacing=10,
                        ),
                    ],
                    spacing=10,
                    tight=True,
                ),
            ),
            ft.Row(
                [
                    ft.ElevatedButton(
                        content=busy_button_content(
                            ft.Icons.SAVE_OUTLINED,
                            "Save Profile",
                            busy=store.operation.status == "validating"
                            and store.operation.message.startswith("Saving"),
                            busy_label="Saving...",
                        ),
                        on_click=lambda _: runtime.save_profile(),
                        style=ft.ButtonStyle(
                            bgcolor=hpe.HPE_GREEN,
                            color=hpe.WHITE,
                            shape=ft.RoundedRectangleBorder(radius=12),
                        ),
                    ),
                    ft.ElevatedButton(
                        content=busy_button_content(
                            ft.Icons.LINK,
                            button_label,
                            busy=store.operation.status in {"validating", "running"}
                            and "connect" in store.operation.message.lower(),
                            busy_label="Connecting...",
                        ),
                        on_click=lambda _: runtime.connect_profile(),
                        disabled=connect_disabled,
                        style=ft.ButtonStyle(
                            bgcolor=hpe.HPE_GREEN if not connect_disabled else hpe.CARBON,
                            color=hpe.WHITE,
                            shape=ft.RoundedRectangleBorder(radius=12),
                        ),
                    ),
                    ft.OutlinedButton(
                        "Disconnect",
                        icon=ft.Icons.LINK_OFF,
                        on_click=lambda _: runtime.disconnect(),
                        visible=store.execution_context.sap_connected,
                    ),
                    ft.TextButton(
                        "Delete Profile",
                        icon=ft.Icons.DELETE_OUTLINE,
                        on_click=lambda _: runtime.delete_profile(),
                        visible=bool(store.selected_profile_id),
                    ),
                ],
                spacing=10,
                wrap=True,
            ),
            status_surface(store.operation),
        ],
        spacing=14,
        tight=True,
    )

    right = ft.Stack([section_card(right_body, padding=20), blocking_overlay(store.operation)])
    return ft.ResponsiveRow(
        [
            ft.Container(content=left, col={"sm": 12, "md": 4}),
            ft.Container(content=right, col={"sm": 12, "md": 8}),
        ],
        columns=12,
        spacing=18,
        run_spacing=18,
    )


@ft.component
def TransactionPanel(runtime: FletRuntime, store, connection_store):
    execution = connection_store.execution_context
    busy = store.operation.status in {"validating", "running"}
    last = store.last_result
    outputs: list[ft.Control] = []
    for label, key, icon in (
        ("Excel export", "excel_path", ft.Icons.TABLE_CHART),
        ("Screenshot", "screenshot_path", ft.Icons.PHOTO_LIBRARY_OUTLINED),
        ("PDF report", "pdf_path", ft.Icons.PICTURE_AS_PDF),
    ):
        if last.get(key):
            outputs.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(icon, size=18, color=hpe.HPE_GREEN),
                            ft.Column(
                                [
                                    ft.Text(label, size=12, weight=ft.FontWeight.W_600),
                                    ft.Text(
                                        Path(last[key]).name,
                                        size=11,
                                        color=hpe.TEXT_SECONDARY,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                ],
                                spacing=3,
                                expand=True,
                            ),
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                    border_radius=14,
                    bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
                    border=ft.border.all(1, ft.Colors.with_opacity(0.10, hpe.WHITE)),
                )
            )

    body = ft.Column(
        [
            section_header(
                "Run Transaction",
                (
                    "Execute the supported monitoring transactions "
                    "through the currently connected profile."
                ),
            ),
            ft.Text(
                (
                    f"Connected with {execution.active_profile_name} | "
                    f"{execution.active_connection.name if execution.active_connection else 'SAP'}"
                    f" | {execution.current_user}"
                )
                if execution.sap_connected
                else "Connect with a saved profile to enable transaction execution.",
                size=12,
                color=hpe.HPE_GREEN if execution.sap_connected else hpe.TEXT_SECONDARY,
            ),
            ft.ResponsiveRow(
                [
                    ft.Container(
                        content=ft.Dropdown(
                            label="Transaction",
                            value=store.selected_transaction,
                            options=[
                                ft.DropdownOption(key=item.code, text=item.option_text)
                                for item in SUPPORTED_TRANSACTIONS
                            ],
                            on_select=lambda e: setattr(
                                store, "selected_transaction", e.control.value
                            ),
                        ),
                        col={ft.ResponsiveRowBreakpoint.XS: 12, ft.ResponsiveRowBreakpoint.XL: 7},
                    ),
                    ft.Container(
                        content=ft.ElevatedButton(
                            content=busy_button_content(
                                ft.Icons.PLAY_ARROW,
                                "Run Transaction",
                                busy=busy,
                                busy_label=f"Running {store.selected_transaction}...",
                            ),
                            on_click=lambda _: runtime.run_transaction(),
                            disabled=not execution.sap_connected or busy,
                            style=ft.ButtonStyle(
                                bgcolor=hpe.HPE_GREEN,
                                color=hpe.WHITE,
                                padding=ft.Padding.symmetric(horizontal=20, vertical=16),
                                shape=ft.RoundedRectangleBorder(radius=12),
                            ),
                        ),
                        alignment=ft.Alignment.CENTER_RIGHT,
                        col={ft.ResponsiveRowBreakpoint.XS: 12, ft.ResponsiveRowBreakpoint.XL: 5},
                    ),
                ],
                columns=12,
                breakpoints=DASHBOARD_BREAKPOINTS,
                spacing={ft.ResponsiveRowBreakpoint.XS: 12, ft.ResponsiveRowBreakpoint.XL: 16},
                run_spacing=14,
            ),
            ft.Row(
                [
                    ft.Checkbox(
                        label="Capture screenshot",
                        value=store.capture_screenshot,
                        on_change=lambda e: setattr(
                            store, "capture_screenshot", bool(e.control.value)
                        ),
                    ),
                    ft.Checkbox(
                        label="Generate PDF report",
                        value=store.generate_pdf,
                        on_change=lambda e: setattr(store, "generate_pdf", bool(e.control.value)),
                    ),
                ],
                spacing=20,
                wrap=True,
            ),
            status_surface(store.operation),
            ft.Divider(height=10),
            ft.Text("Last Run Output", size=13, weight=ft.FontWeight.W_600),
            ft.Column(
                outputs
                or [
                    empty_state(
                        ft.Icons.INSERT_CHART_OUTLINED,
                        "No transaction run yet",
                        (
                            "Run SM50, SM51, ST06, or DB02 through the active "
                            "profile to generate managed outputs."
                        ),
                    )
                ],
                spacing=8,
                tight=True,
            ),
        ],
        spacing=14,
        tight=True,
    )
    return section_card(body)


@ft.component
def FilesPanel(runtime: FletRuntime, store):
    open_file = ft.use_callback(lambda path: runtime.open_file(path), [runtime])
    delete_file = ft.use_callback(lambda path: runtime.delete_file(path), [runtime])
    rows = ft.use_memo(
        lambda: [
            MemoFileRow(
                item=item,
                on_open=open_file,
                on_delete=delete_file,
                key=str(item.path),
            )
            for item in store.items
        ],
        [
            tuple(
                (str(item.path), item.size_bytes, item.modified_at.isoformat())
                for item in store.items
            ),
            open_file,
            delete_file,
        ],
    )
    body = ft.Column(
        [
            section_header(
                "Exported Files",
                (
                    "Browse and manage the generated Excel, screenshot, "
                    "and PDF outputs stored on this workstation."
                ),
                actions=[
                    ft.IconButton(
                        icon=ft.Icons.REFRESH, on_click=lambda _: runtime.refresh_files()
                    ),
                    ft.IconButton(
                        icon=ft.Icons.FOLDER_OPEN, on_click=lambda _: runtime.open_current_folder()
                    ),
                ],
            ),
            ft.Row(
                [
                    ft.TextButton(
                        "Excel", on_click=lambda _: runtime.change_file_category("excel")
                    ),
                    ft.TextButton(
                        "Screenshots",
                        on_click=lambda _: runtime.change_file_category("screenshots"),
                    ),
                    ft.TextButton("PDF", on_click=lambda _: runtime.change_file_category("pdf")),
                ],
                spacing=8,
                wrap=True,
            ),
            ft.Text(
                f"Folder: {store.current_folder}",
                size=12,
                color=hpe.TEXT_SECONDARY,
                selectable=True,
            ),
            status_surface(store.operation),
            ft.Column(
                rows
                or [
                    empty_state(
                        ft.Icons.FOLDER_COPY_OUTLINED,
                        "No files found",
                        (
                            "Generated outputs for this category will "
                            "appear here after a run completes."
                        ),
                    )
                ],
                spacing=8,
                tight=True,
            ),
        ],
        spacing=12,
        tight=True,
    )
    return section_card(body, padding=18)


@ft.component
def HistoryPanel(runtime: FletRuntime, store):
    delete_history_entry = ft.use_callback(
        lambda entry_id: runtime.delete_history_entry(entry_id), [runtime]
    )
    rows = ft.use_memo(
        lambda: [
            MemoHistoryRow(entry=item, on_delete=delete_history_entry, key=item.id)
            for item in store.entries[:20]
        ],
        [
            tuple(
                (item.id, item.status, item.timestamp, item.transaction)
                for item in store.entries[:20]
            ),
            delete_history_entry,
        ],
    )
    body = ft.Column(
        [
            section_header(
                "Execution History",
                "Recent transaction runs and their generated outputs.",
                actions=[
                    ft.IconButton(
                        icon=ft.Icons.REFRESH, on_click=lambda _: runtime.refresh_history()
                    )
                ],
            ),
            status_surface(store.operation),
            ft.Column(
                rows
                or [
                    empty_state(
                        ft.Icons.HISTORY_OUTLINED,
                        "No history yet",
                        (
                            "Completed transaction runs will appear here "
                            "with status and output details."
                        ),
                    )
                ],
                spacing=8,
                tight=True,
            ),
        ],
        spacing=12,
        tight=True,
    )
    return section_card(body, padding=18)


@ft.component
def DashboardView(
    runtime: FletRuntime, connection_store, transaction_store, files_store, history_store
):
    execution = connection_store.execution_context
    history_entries = history_store.entries
    profile_count = len(connection_store.profiles)
    history_count = len(history_entries)
    latest_entry = history_entries[0] if history_entries else None
    history_detail = (
        f"Latest run: {latest_entry.transaction} ({latest_entry.status})."
        if latest_entry
        else "No execution history recorded yet."
    )
    return ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Container(
                                content=ft.Text(
                                    "DESKTOP WORKSPACE",
                                    size=10,
                                    weight=ft.FontWeight.W_600,
                                    color=hpe.CYAN,
                                ),
                                padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                                border_radius=999,
                                bgcolor=ft.Colors.with_opacity(0.10, hpe.CYAN),
                            ),
                            ft.Text("Operational Workspace", size=24, weight=ft.FontWeight.W_700),
                            ft.Text(
                                (
                                    "Profiles, transaction runs, exported files, "
                                    "and execution history in one desktop workspace."
                                ),
                                size=12,
                                color=hpe.TEXT_SECONDARY,
                            ),
                        ],
                        spacing=6,
                        tight=True,
                    ),
                    padding=ft.Padding.only(bottom=4),
                ),
                ft.ResponsiveRow(
                    controls=[
                        ft.Container(
                            content=stat_tile(
                                "Connection",
                                execution.current_user or "Connected"
                                if execution.sap_connected
                                else "Disconnected",
                                "SAP automation session is attached and ready."
                                if execution.sap_connected
                                else "Open SAP Logon and connect a scriptable session.",
                                icon=ft.Icons.LINK
                                if execution.sap_connected
                                else ft.Icons.LINK_OFF,
                                accent=hpe.HPE_GREEN if execution.sap_connected else hpe.ERROR,
                            ),
                            col={
                                ft.ResponsiveRowBreakpoint.XS: 12,
                                ft.ResponsiveRowBreakpoint.LG: 3,
                            },
                        ),
                        ft.Container(
                            content=stat_tile(
                                "Active System",
                                execution.active_profile_name or "No active system",
                                f"Host: {execution.active_connection.server}"
                                if execution.active_connection
                                else "Attach a SAP session to populate this workspace.",
                                icon=ft.Icons.DNS,
                                accent=hpe.CYAN,
                            ),
                            col={
                                ft.ResponsiveRowBreakpoint.XS: 12,
                                ft.ResponsiveRowBreakpoint.LG: 3,
                            },
                        ),
                        ft.Container(
                            content=stat_tile(
                                "Saved Profiles",
                                str(profile_count),
                                "Saved profiles define system, user, and login strategy locally.",
                                icon=ft.Icons.BOOKMARK_BORDER,
                                accent=hpe.HPE_GREEN,
                            ),
                            col={
                                ft.ResponsiveRowBreakpoint.XS: 12,
                                ft.ResponsiveRowBreakpoint.LG: 3,
                            },
                        ),
                        ft.Container(
                            content=stat_tile(
                                "Recent Runs",
                                str(history_count),
                                history_detail,
                                icon=ft.Icons.HISTORY_OUTLINED,
                                accent=hpe.WARNING,
                            ),
                            col={
                                ft.ResponsiveRowBreakpoint.XS: 12,
                                ft.ResponsiveRowBreakpoint.LG: 3,
                            },
                        ),
                    ],
                    columns=12,
                    breakpoints=DASHBOARD_BREAKPOINTS,
                    spacing=DASHBOARD_SPACING,
                    run_spacing=DASHBOARD_SPACING,
                ),
                ft.ResponsiveRow(
                    controls=[
                        ft.Container(
                            content=ConnectionPanel(runtime, connection_store),
                            col={
                                ft.ResponsiveRowBreakpoint.XS: 12,
                                ft.ResponsiveRowBreakpoint.LG: 7,
                            },
                        ),
                        ft.Container(
                            content=TransactionPanel(runtime, transaction_store, connection_store),
                            col={
                                ft.ResponsiveRowBreakpoint.XS: 12,
                                ft.ResponsiveRowBreakpoint.LG: 5,
                            },
                        ),
                        ft.Container(
                            content=FilesPanel(runtime, files_store),
                            col={
                                ft.ResponsiveRowBreakpoint.XS: 12,
                                ft.ResponsiveRowBreakpoint.LG: 7,
                            },
                        ),
                        ft.Container(
                            content=HistoryPanel(runtime, history_store),
                            col={
                                ft.ResponsiveRowBreakpoint.XS: 12,
                                ft.ResponsiveRowBreakpoint.LG: 5,
                            },
                        ),
                    ],
                    columns=12,
                    breakpoints=DASHBOARD_BREAKPOINTS,
                    spacing=DASHBOARD_SPACING,
                    run_spacing=DASHBOARD_SPACING,
                ),
            ],
            spacing=18,
            tight=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        expand=True,
        padding=20,
    )


@ft.component
def BatchesView(runtime: FletRuntime, store, connection_store):
    select_batch = ft.use_callback(lambda batch_id: runtime.select_batch(batch_id), [runtime])
    profile_map = ft.use_memo(
        lambda: _profile_name_map(connection_store.profiles),
        [tuple((item.id, item.name) for item in connection_store.profiles)],
    )
    batch_rows = ft.use_memo(
        lambda: [
            MemoBatchCard(
                batch=item,
                selected=item.id == store.selected_batch_id,
                next_run=store.next_run_by_batch_id.get(item.id, "Manual"),
                profile_name=profile_map.get(item.profile_id, "Missing profile"),
                on_select=select_batch,
                key=item.id,
            )
            for item in store.batches
        ],
        [
            tuple(
                (item.id, item.name, item.profile_id, item.enabled, item.schedule_times)
                for item in store.batches
            ),
            store.selected_batch_id,
            tuple(sorted(store.next_run_by_batch_id.items())),
            tuple(sorted(profile_map.items())),
            select_batch,
        ],
    )
    execution = connection_store.execution_context
    run_allowed = bool(
        store.selected_batch_id
        and execution.sap_connected
        and execution.active_profile_id == store.draft.profile_id
        and not store.dirty
    )
    connected_hint = (
        f"Connected with required profile: {profile_map.get(store.draft.profile_id, 'Profile')}"
        if run_allowed
        else (
            (
                f"Connect with profile "
                f"'{profile_map.get(store.draft.profile_id, 'Profile')}' "
                "to run this batch."
            )
            if store.draft.profile_id
            else "Select a profile for this batch."
        )
    )
    body_left = section_card(
        ft.Column(
            [
                section_header(
                    "Saved Batches",
                    "Each batch is bound to one saved profile.",
                    actions=[
                        ft.ElevatedButton(
                            content=ft.Row(
                                [ft.Icon(ft.Icons.ADD, size=18), ft.Text("New Batch")],
                                spacing=6,
                                tight=True,
                            ),
                            on_click=lambda _: runtime.new_batch(),
                            style=ft.ButtonStyle(
                                bgcolor=hpe.BLUE,
                                color=hpe.WHITE,
                                shape=ft.RoundedRectangleBorder(radius=12),
                            ),
                        )
                    ],
                ),
                ft.Column(
                    batch_rows
                    or [
                        empty_state(
                            ft.Icons.SCHEDULE_SEND_OUTLINED,
                            "No batches created",
                            (
                                "Create a batch to group SM50, SM51, ST06, "
                                "and DB02 runs under a saved profile."
                            ),
                        )
                    ],
                    spacing=10,
                    tight=True,
                ),
            ],
            spacing=16,
            tight=True,
        ),
        padding=18,
    )

    body_right = ft.Column(
        [
            section_header(
                "Batch Editor",
                "Batches run only through their required saved profile.",
            ),
            ft.TextField(
                label="Batch Name",
                value=store.draft.name,
                on_change=lambda e: runtime.update_batch_field("name", e.control.value),
            ),
            ft.Dropdown(
                label="Required Profile",
                value=store.draft.profile_id or None,
                options=[
                    ft.DropdownOption(
                        key=item.id,
                        text=f"{item.name} ({item.connection_name} / {item.username})",
                    )
                    for item in connection_store.profiles
                ],
                on_select=lambda e: runtime.update_batch_field("profile_id", e.control.value),
            ),
            ft.Text(
                connected_hint,
                size=12,
                color=hpe.HPE_GREEN if run_allowed else hpe.WARNING,
            ),
            ft.Divider(height=10),
            ft.Text("Transactions", size=14, weight=ft.FontWeight.W_600),
            ft.Column(
                [
                    ft.Checkbox(
                        label=item.option_text,
                        value=item.code in store.draft.transactions,
                        on_change=lambda e, code=item.code: runtime.toggle_batch_transaction(
                            code, bool(e.control.value)
                        ),
                    )
                    for item in SUPPORTED_TRANSACTIONS
                ],
                spacing=10,
                tight=True,
            ),
            ft.Divider(height=10),
            ft.Switch(
                label="Enable daily schedule",
                value=store.draft.enabled,
                on_change=lambda e: runtime.update_batch_field("enabled", bool(e.control.value)),
            ),
            ft.ResponsiveRow(
                [
                    ft.Container(
                        content=ft.TextField(
                            label="Add schedule time (HH:MM)",
                            value=store.schedule_input,
                            on_change=lambda e: setattr(store, "schedule_input", e.control.value),
                        ),
                        col={ft.ResponsiveRowBreakpoint.XS: 12, ft.ResponsiveRowBreakpoint.MD: 8},
                    ),
                    ft.Container(
                        content=ft.OutlinedButton(
                            "Add Time",
                            icon=ft.Icons.ADD_ALARM,
                            on_click=lambda _: runtime.add_schedule_time(),
                            width=160,
                        ),
                        col={ft.ResponsiveRowBreakpoint.XS: 12, ft.ResponsiveRowBreakpoint.MD: 4},
                    ),
                ],
                columns=12,
                breakpoints=DASHBOARD_BREAKPOINTS,
                spacing={ft.ResponsiveRowBreakpoint.XS: 10, ft.ResponsiveRowBreakpoint.MD: 12},
                run_spacing=10,
            ),
            ft.Row(
                [
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Text(time_value, size=11),
                                ft.IconButton(
                                    icon=ft.Icons.CLOSE,
                                    icon_size=14,
                                    on_click=lambda _,
                                    current=time_value: runtime.remove_schedule_time(current),
                                ),
                            ],
                            spacing=6,
                            tight=True,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                        border_radius=999,
                        bgcolor=ft.Colors.with_opacity(0.10, hpe.CYAN),
                    )
                    for time_value in store.draft.schedule_times
                ],
                spacing=8,
                wrap=True,
            ),
            status_surface(store.operation),
            ft.Row(
                [
                    ft.ElevatedButton(
                        content=busy_button_content(
                            ft.Icons.SAVE_OUTLINED,
                            "Save Batch",
                            busy=store.operation.status == "validating",
                            busy_label="Saving...",
                        ),
                        on_click=lambda _: runtime.save_batch(),
                        style=ft.ButtonStyle(
                            bgcolor=hpe.HPE_GREEN,
                            color=hpe.WHITE,
                            shape=ft.RoundedRectangleBorder(radius=12),
                        ),
                    ),
                    ft.OutlinedButton(
                        content=busy_button_content(
                            ft.Icons.PLAY_ARROW,
                            "Run Now",
                            busy=store.operation.status in {"running", "validating"}
                            and "batch" in store.operation.message.lower(),
                            busy_label="Running batch...",
                        ),
                        on_click=lambda _: runtime.run_batch(),
                        disabled=not run_allowed,
                    ),
                    ft.TextButton(
                        "Delete Batch",
                        icon=ft.Icons.DELETE_OUTLINE,
                        on_click=lambda _: runtime.delete_batch(),
                        visible=bool(store.selected_batch_id),
                    ),
                ],
                spacing=10,
                wrap=True,
            ),
        ],
        spacing=14,
        tight=True,
    )

    return ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text("Batch Management", size=24, weight=ft.FontWeight.W_700),
                            ft.Text(
                                (
                                    "Create, schedule, and execute "
                                    "monitoring batches through saved profiles."
                                ),
                                size=12,
                                color=hpe.TEXT_SECONDARY,
                            ),
                        ],
                        spacing=6,
                        tight=True,
                    ),
                    padding=ft.Padding.only(bottom=4),
                ),
                ft.ResponsiveRow(
                    [
                        ft.Container(content=body_left, col={"sm": 12, "md": 4}),
                        ft.Container(
                            content=ft.Stack(
                                [
                                    section_card(body_right, padding=20),
                                    blocking_overlay(store.operation),
                                ]
                            ),
                            col={"sm": 12, "md": 8},
                        ),
                    ],
                    columns=12,
                    spacing=18,
                    run_spacing=18,
                ),
            ],
            spacing=18,
            tight=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        expand=True,
        padding=ft.Padding.only(left=20, top=20, right=20, bottom=28),
    )


@ft.component
def SettingsView(runtime: FletRuntime, store):
    def _health_card(title: str, message: str, available: bool):
        color = hpe.HPE_GREEN if available else hpe.WARNING
        icon = ft.Icons.CHECK_CIRCLE if available else ft.Icons.WARNING_AMBER_ROUNDED
        return ft.Container(
            content=ft.Row(
                [
                    ft.Container(
                        content=ft.Icon(icon, color=color, size=18),
                        padding=ft.Padding.all(10),
                        border_radius=12,
                        bgcolor=ft.Colors.with_opacity(0.10, color),
                    ),
                    ft.Column(
                        [
                            ft.Text(title, size=13, weight=ft.FontWeight.W_600),
                            ft.Text(message, size=11, color=hpe.TEXT_SECONDARY),
                        ],
                        spacing=4,
                        expand=True,
                    ),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            border_radius=16,
            bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
            border=ft.border.all(1, ft.Colors.with_opacity(0.10, hpe.WHITE)),
        )

    storage_card = section_card(
        ft.Column(
            [
                section_header(
                    "Managed Storage",
                    "Application-owned data is stored locally under Local AppData.",
                ),
                ft.Text("Storage Root", size=13, weight=ft.FontWeight.W_600),
                ft.Text(
                    store.storage_root,
                    selectable=True,
                    size=12,
                    color=hpe.TEXT_SECONDARY,
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
            spacing=12,
            tight=True,
        ),
        padding=18,
    )
    health_card = section_card(
        ft.Column(
            [
                section_header(
                    "Operational Health", "Review local credential and audit readiness."
                ),
                _health_card(
                    "Credential Storage",
                    f"Windows credential backend ready: {store.keyring_status.source}"
                    if store.keyring_status.available
                    else (
                        "Credential backend unavailable: "
                        f"{store.keyring_status.reason or 'Unavailable'}"
                    ),
                    store.keyring_status.available,
                ),
                _health_card(
                    "Audit Logging",
                    f"Windows Event Log source active: {store.audit_status.source}"
                    if store.audit_status.available
                    else (
                        "Windows Event Log unavailable: "
                        f"{store.audit_status.reason or 'Unavailable'}"
                    ),
                    store.audit_status.available,
                ),
            ],
            spacing=12,
            tight=True,
        ),
        padding=18,
    )
    retention_card = ft.Stack(
        [
            section_card(
                ft.Column(
                    [
                        section_header(
                            "Retention Controls",
                            "Adjust managed export, history, and debug log retention.",
                        ),
                        ft.TextField(
                            label="Export Retention (days)",
                            value=store.export_retention_text,
                            on_change=lambda e: setattr(
                                store, "export_retention_text", e.control.value
                            ),
                        ),
                        ft.TextField(
                            label="History Retention (days)",
                            value=store.history_retention_text,
                            on_change=lambda e: setattr(
                                store, "history_retention_text", e.control.value
                            ),
                        ),
                        ft.TextField(
                            label="Debug Log Retention (days)",
                            value=store.debug_log_retention_text,
                            on_change=lambda e: setattr(
                                store, "debug_log_retention_text", e.control.value
                            ),
                        ),
                        ft.Switch(
                            label="Enable Windows Event Log audit",
                            value=store.windows_event_logging_enabled,
                            on_change=lambda e: setattr(
                                store, "windows_event_logging_enabled", bool(e.control.value)
                            ),
                        ),
                        ft.Row(
                            [
                                ft.ElevatedButton(
                                    content=busy_button_content(
                                        ft.Icons.SAVE_OUTLINED,
                                        "Save Settings",
                                        busy=store.operation.status == "validating",
                                        busy_label="Saving...",
                                    ),
                                    on_click=lambda _: runtime.save_settings(),
                                    style=ft.ButtonStyle(
                                        bgcolor=hpe.HPE_GREEN,
                                        color=hpe.WHITE,
                                        shape=ft.RoundedRectangleBorder(radius=12),
                                    ),
                                ),
                                ft.OutlinedButton(
                                    content=busy_button_content(
                                        ft.Icons.CLEANING_SERVICES_OUTLINED,
                                        "Run Cleanup Now",
                                        busy=store.operation.status in {"running", "validating"}
                                        and "cleanup" in store.operation.message.lower(),
                                        busy_label="Cleaning...",
                                    ),
                                    on_click=lambda _: runtime.run_cleanup(),
                                ),
                            ],
                            spacing=10,
                            wrap=True,
                        ),
                        status_surface(store.operation),
                    ],
                    spacing=14,
                    tight=True,
                ),
                padding=18,
            ),
            blocking_overlay(store.operation),
        ]
    )
    return ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text("Application Settings", size=24, weight=ft.FontWeight.W_700),
                            ft.Text(
                                (
                                    "Review storage, audit health, and "
                                    "retention controls for the desktop client."
                                ),
                                size=12,
                                color=hpe.TEXT_SECONDARY,
                            ),
                        ],
                        spacing=6,
                        tight=True,
                    ),
                    padding=ft.Padding.only(bottom=4),
                ),
                ft.ResponsiveRow(
                    [
                        ft.Container(content=storage_card, col={"sm": 12, "md": 12}),
                        ft.Container(content=health_card, col={"sm": 12, "md": 5}),
                        ft.Container(content=retention_card, col={"sm": 12, "md": 7}),
                    ],
                    columns=12,
                    spacing=18,
                    run_spacing=18,
                ),
            ],
            spacing=18,
            tight=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        expand=True,
        padding=ft.Padding.only(left=20, top=20, right=20, bottom=28),
    )


@ft.component
def AppShell(
    page: ft.Page,
    runtime: FletRuntime,
    shell_store,
    connection_store,
    transaction_store,
    batch_store,
    files_store,
    history_store,
    settings_store,
):
    nav_index, set_nav_index = ft.use_state(0)
    width, set_width = ft.use_state(viewport_width(page))
    ft.use_effect(
        lambda: setattr(page, "on_resize", lambda _: set_width(viewport_width(page))),
        [page],
    )
    rail_settings = navigation_rail_settings(width)
    current_view = (
        DashboardView(runtime, connection_store, transaction_store, files_store, history_store)
        if nav_index == 0
        else BatchesView(runtime, batch_store, connection_store)
        if nav_index == 1
        else SettingsView(runtime, settings_store)
    )
    return ft.Column(
        [
            ft.Container(
                content=ft.Row(
                    [
                        ft.Container(
                            content=ft.Icon(ft.Icons.TERMINAL, size=24, color=hpe.HPE_GREEN),
                            padding=ft.Padding.all(10),
                            border_radius=14,
                            bgcolor=ft.Colors.with_opacity(0.08, hpe.HPE_GREEN),
                        ),
                        ft.Column(
                            [
                                ft.Text(
                                    APP_TITLE,
                                    size=22,
                                    weight=ft.FontWeight.W_700,
                                    color=hpe.WHITE,
                                ),
                                ft.Text(
                                    "Desktop monitoring workspace",
                                    size=12,
                                    color=hpe.TEXT_SECONDARY,
                                    visible=rail_settings["extended"],
                                ),
                            ],
                            spacing=4,
                            tight=True,
                            expand=True,
                        ),
                        ft.Text("HPE", size=14, weight=ft.FontWeight.W_600, color=hpe.JADE_GREEN),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.Padding.symmetric(horizontal=20, vertical=16),
                bgcolor=hpe.CHARCOAL,
            ),
            ft.Row(
                [
                    ft.NavigationRail(
                        selected_index=nav_index,
                        label_type=rail_settings["label_type"],
                        min_width=rail_settings["min_width"],
                        min_extended_width=rail_settings["min_extended_width"],
                        extended=rail_settings["extended"],
                        destinations=[
                            ft.NavigationRailDestination(
                                icon=ft.Icons.DASHBOARD_OUTLINED,
                                selected_icon=ft.Icons.DASHBOARD,
                                label="Dashboard",
                            ),
                            ft.NavigationRailDestination(
                                icon=ft.Icons.SCHEDULE_OUTLINED,
                                selected_icon=ft.Icons.SCHEDULE,
                                label="Batches",
                            ),
                            ft.NavigationRailDestination(
                                icon=ft.Icons.SETTINGS_OUTLINED,
                                selected_icon=ft.Icons.SETTINGS,
                                label="Settings",
                            ),
                        ],
                        on_change=lambda e: set_nav_index(e.control.selected_index),
                        bgcolor=hpe.DARK_CARBON,
                        indicator_color=hpe.HPE_GREEN,
                        group_alignment=-1.0,
                    ),
                    ft.VerticalDivider(width=1, color=ft.Colors.with_opacity(0.10, hpe.WHITE)),
                    ft.Container(content=current_view, expand=True),
                ],
                expand=True,
                spacing=0,
            ),
            shell_status_bar(shell_store.status_message, shell_store.status_tone),
        ],
        expand=True,
        spacing=0,
    )


def main(page: ft.Page):
    page.title = f"{APP_TITLE} v{APP_VERSION} - HPE"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.spacing = 0
    page.window.width = 1100
    page.window.height = 750
    page.window.min_width = MIN_WINDOW_WIDTH
    page.window.min_height = MIN_WINDOW_HEIGHT
    page.theme = build_app_theme()
    page.dark_theme = page.theme
    page.bgcolor = hpe.MIDNIGHT

    app = create_application()
    runtime = FletRuntime(page, app)
    runtime.bootstrap()
    app.start_scheduler()

    logger.info("SAP Automation GUI started")
    audit_event("app_start", "success")
    page.render(
        AppShell,
        page,
        runtime,
        runtime.shell,
        runtime.connection,
        runtime.transaction,
        runtime.batches,
        runtime.files,
        runtime.history,
        runtime.settings,
    )


def run() -> None:
    ft.run(main)
