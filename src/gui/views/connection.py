"""
Connection view - SAP connection management section.
"""
import flet as ft
import subprocess
import time
from typing import Optional
import logging
from src.gui import hpe_colors as hpe

logger = logging.getLogger(__name__)


class ConnectionView(ft.Container):
    """SAP Connection section with profile management."""
    
    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._build()
    
    def _build(self):
        """Build the connection view UI."""
        
        # Profile dropdown
        self.profile_dropdown = ft.Dropdown(
            label="Profile",
            options=[
                ft.dropdown.Option(key=p['name'], text=p['name']) 
                for p in self.state.profiles
            ],
            width=180,
            on_select=self._on_profile_select
        )
        
        # System dropdown (from SAP Logon)
        self.system_dropdown = ft.Dropdown(
            label="SAP System",
            options=[
                ft.dropdown.Option(key=c['sid'], text=f"{c['name']} ({c['sid']})") 
                for c in self.state.sap_connections
            ],
            width=220,
            on_select=self._on_system_select
        )
        
        # Auto-select first connection
        if self.state.sap_connections:
            self.system_dropdown.value = self.state.sap_connections[0]['sid']
        
        # Input fields
        self.client_field = ft.TextField(label="Client", width=80, value="100")
        self.user_field = ft.TextField(label="Username", width=140, value="")
        self.password_field = ft.TextField(
            label="Password", 
            password=True, 
            can_reveal_password=True, 
            width=140
        )
        
        # Buttons - Flet 0.80+ uses content= with Row for icon+text
        self.connect_btn = ft.ElevatedButton(
            content=ft.Row([
                ft.Icon(ft.Icons.LINK, size=18),
                ft.Text("Connect"),
            ], spacing=5, tight=True),
            on_click=self._on_connect_click,
            style=ft.ButtonStyle(
                bgcolor=hpe.HPE_GREEN,
                color=hpe.WHITE
            )
        )
        
        self.save_profile_btn = ft.IconButton(
            icon=ft.Icons.SAVE,
            tooltip="Save Profile",
            on_click=self._on_save_profile
        )
        
        # Connection indicator
        self.indicator_icon = ft.Icon(ft.Icons.CIRCLE, color=ft.Colors.RED_400, size=12)
        self.indicator_text = ft.Text("Disconnected", size=12)
        self.connection_indicator = ft.Container(
            content=ft.Row([
                self.indicator_icon,
                self.indicator_text,
            ], spacing=5),
            padding=ft.Padding(10, 5, 10, 5),
            border_radius=20,
            bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
        )
        
        # Auto-load first profile
        if self.state.profiles:
            self.profile_dropdown.value = self.state.profiles[0]['name']
            self._load_profile_data(self.state.profiles[0])
        
        # Layout
        self.content = ft.Column([
            ft.Row([
                ft.Text("SAP Connection", size=16, weight=ft.FontWeight.W_500),
                self.connection_indicator,
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([
                self.profile_dropdown, 
                self.system_dropdown, 
                self.client_field
            ], spacing=10, wrap=True),
            ft.Row([
                self.user_field, 
                self.password_field, 
                self.save_profile_btn, 
                self.connect_btn
            ], spacing=10, wrap=True),
        ], spacing=12)
        
        self.padding = 20
        self.bgcolor = ft.Colors.with_opacity(0.05, ft.Colors.WHITE)
        self.border_radius = 10
    
    def _on_profile_select(self, e):
        """Handle profile selection."""
        if not self.profile_dropdown.value:
            return
        
        for p in self.state.profiles:
            if p['name'] == self.profile_dropdown.value:
                self._load_profile_data(p)
                self._page.update()
                break
    
    def _load_profile_data(self, profile: dict):
        """Load profile data into fields."""
        # Match system to dropdown
        sys_val = profile.get('system', '')
        for c in self.state.sap_connections:
            if c['sid'] == sys_val or c['name'] == sys_val:
                self.system_dropdown.value = c['sid']
                break
        
        self.client_field.value = profile.get('client', '100')
        self.user_field.value = profile.get('user', '')
        self.password_field.value = profile.get('password', '')
        
        self.state.set_status(f"Loaded profile: {profile['name']}", ft.Colors.BLUE_400)
    
    def _on_system_select(self, e):
        """Handle system selection."""
        if self.system_dropdown.value:
            for c in self.state.sap_connections:
                if c['sid'] == self.system_dropdown.value:
                    self.state.set_status(
                        f"Selected: {c['name']} - {c['server']}", 
                        ft.Colors.BLUE_400
                    )
                    break
            self._page.update()
    
    def _on_save_profile(self, e):
        """Save current inputs as profile."""
        if not self.system_dropdown.value or not self.user_field.value:
            self.state.set_status("Select system and enter username", ft.Colors.RED_400)
            return
        
        from src.config.profiles import Profile, add_or_update_profile, load_profiles
        
        name = f"{self.system_dropdown.value}_{self.user_field.value}"
        profile = Profile(
            name=name,
            system=self.system_dropdown.value,
            client=self.client_field.value,
            user=self.user_field.value,
            password=self.password_field.value
        )
        
        add_or_update_profile(profile)
        
        # Reload profiles
        profiles = load_profiles()
        self.state.profiles = [p.to_dict() for p in profiles]
        
        # Update dropdown
        self.profile_dropdown.options = [
            ft.dropdown.Option(key=p['name'], text=p['name']) 
            for p in self.state.profiles
        ]
        self.profile_dropdown.value = name
        
        self.state.set_status(f"✓ Profile '{name}' saved", ft.Colors.GREEN_400)
        self._page.update()
    
    def _on_connect_click(self, e):
        """Handle connect button click."""
        # Validate
        sid = self.system_dropdown.value
        if not sid:
            self.state.set_status("Select SAP system", ft.Colors.RED_400)
            return
        if not self.user_field.value or not self.password_field.value:
            self.state.set_status("Enter username and password", ft.Colors.RED_400)
            return
        
        self.state.set_status("Launching SAP and logging in...", ft.Colors.BLUE_400)
        self.state.show_progress(True)
        self._page.update()
        
        try:
            import win32com.client
            from src.core.sap_utils import get_sapshcut_path
            
            sapshcut = get_sapshcut_path()
            if not sapshcut:
                self.state.set_status("sapshcut.exe not found", ft.Colors.RED_400)
                self.state.show_progress(False)
                return
            
            # Launch SAP
            cmd = [
                str(sapshcut),
                f"-system={sid}",
                f"-client={self.client_field.value or '100'}",
                f"-user={self.user_field.value}",
                f"-pw={self.password_field.value}",
                "-language=EN",
                "-maxgui"
            ]
            subprocess.Popen(cmd, shell=False)
            
            self.state.set_status("SAP launching... waiting for login...", ft.Colors.BLUE_400)
            self._page.update()
            
            # Wait for login
            max_wait = 30
            start_time = time.time()
            
            while time.time() - start_time < max_wait:
                time.sleep(2)
                try:
                    sap = win32com.client.GetObject("SAPGUI")
                    app = sap.GetScriptingEngine
                    if app and app.Children.Count > 0:
                        conn = app.Children(0)
                        if conn.Children.Count > 0:
                            session = conn.Children(0)
                            user = session.Info.User
                            if user:
                                self.state.session = session
                                self.state.sap_connected = True
                                self.state.current_user = user
                                self._update_indicator(True, user)
                                self.state.set_status(f"✓ Connected as {user}", ft.Colors.GREEN_400)
                                self.state.show_progress(False)
                                self.state.notify_connect()
                                self._page.update()
                                return
                except:
                    pass
                
                elapsed = int(time.time() - start_time)
                self.state.set_status(f"Waiting for SAP login... ({elapsed}s)", ft.Colors.BLUE_400)
                self._page.update()
            
            # Timeout
            self.state.set_status("Timeout waiting for SAP. Check credentials.", ft.Colors.AMBER_400)
            self.state.sap_connected = False
            
        except Exception as ex:
            self.state.set_status(f"Error: {str(ex)[:50]}", ft.Colors.RED_400)
            self.state.sap_connected = False
            self._update_indicator(False)
        
        self.state.show_progress(False)
        self._page.update()
    
    def _update_indicator(self, connected: bool, user: str = ""):
        """Update connection indicator."""
        if connected:
            self.indicator_icon.color = ft.Colors.GREEN_400
            self.indicator_text.value = f"Connected: {user}"
        else:
            self.indicator_icon.color = ft.Colors.RED_400
            self.indicator_text.value = "Disconnected"
