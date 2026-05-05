"""
MacOS Session Manager for Appium automation
Handles session creation, management, and cleanup
"""

import uuid
import time
import os
import subprocess
from urllib.parse import urlparse
import urllib.request
from typing import Dict, Optional, Any
from appium import webdriver
try:
    # Appium Python Client v5+
    from appium.options.mac import Mac2Options
except Exception:
    Mac2Options = None
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException


class MacOSSessionManager:
    """Manages Appium sessions for macOS automation"""
    
    def __init__(self, appium_server_url: str = "http://127.0.0.1:4723"):
        self.appium_server_url = appium_server_url
        self.sessions: Dict[str, webdriver.Remote] = {}
        self.session_metadata: Dict[str, Dict[str, Any]] = {}
        # Appium server process management
        self._appium_proc: Optional[subprocess.Popen] = None
        self._server_started_by_manager: bool = False

    def _parse_server_endpoint(self) -> Dict[str, Any]:
        """Parse the Appium server endpoint into host/port."""
        parsed = urlparse(self.appium_server_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 4723
        return {"host": host, "port": port}

    def _is_appium_running(self) -> bool:
        """Check if Appium server is reachable via /status endpoint."""
        try:
            with urllib.request.urlopen(f"{self.appium_server_url}/status", timeout=2) as resp:
                return resp.status == 200
        except Exception:
            return False

    def _start_appium_server(self):
        """Start Appium server if it's not already running."""
        if self._is_appium_running():
            return

        endpoint = self._parse_server_endpoint()
        host, port = endpoint["host"], endpoint["port"]

        # Allow overriding the start command via environment variable
        env_cmd = os.environ.get("APPIUM_START_CMD")
        if env_cmd:
            # Run the provided command in a shell for flexibility
            self._appium_proc = subprocess.Popen(
                env_cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT
            )
            self._server_started_by_manager = True
        else:
            # Preferred: npx appium (doesn't require global install)
            cmd_npx = [
                "npx", "appium", "-a", str(host), "-p", str(port), "--log-level", "info"
            ]
            try:
                self._appium_proc = subprocess.Popen(
                    cmd_npx, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT
                )
                self._server_started_by_manager = True
            except FileNotFoundError:
                # Fallback: global appium
                cmd_global = [
                    "appium", "server", "--port", str(port), "--log-level", "info"
                ]
                self._appium_proc = subprocess.Popen(
                    cmd_global, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT
                )
                self._server_started_by_manager = True

        # Wait until server is up (timeout ~15s)
        for _ in range(30):
            if self._is_appium_running():
                return
            time.sleep(0.5)
        # If we reach here, server failed to start
        raise Exception("Failed to start Appium server automatically")

    def _stop_appium_server(self):
        """Stop Appium server if it was started by this manager."""
        if self._server_started_by_manager and self._appium_proc:
            try:
                self._appium_proc.terminate()
                try:
                    self._appium_proc.wait(timeout=5)
                except Exception:
                    self._appium_proc.kill()
            finally:
                self._appium_proc = None
                self._server_started_by_manager = False
    
    def create_session(self, bundle_id: str, session_id: Optional[str] = None) -> str:
        """
        Create a new Appium session for a macOS application
        
        Args:
            bundle_id: The bundle ID of the macOS application
            session_id: Optional custom session ID, generates UUID if not provided
            
        Returns:
            str: The session ID
        """
        if session_id is None:
            session_id = str(uuid.uuid4())
        
        # Ensure Appium server is running before creating the session
        self._start_appium_server()

        # Default capabilities for macOS using Appium options (v5+)
        try:
            if Mac2Options is not None:
                options = Mac2Options()
                options.set_capability('platformName', 'mac')
                options.set_capability('automationName', 'Mac2')
                options.set_capability('bundleId', bundle_id)
                # Avoid pinning platformVersion to prevent incompatibilities
                options.set_capability('showServerLogs', True)
                options.set_capability('systemPort', 10101 + len(self.sessions))
                driver = webdriver.Remote(self.appium_server_url, options=options)
            else:
                # Fallback for older client versions
                desired_caps = {
                    'platformName': 'mac',
                    'automationName': 'Mac2',
                    'bundleId': bundle_id,
                    'showServerLogs': True,
                    'systemPort': 10101 + len(self.sessions)
                }
                driver = webdriver.Remote(self.appium_server_url, desired_caps)
            self.sessions[session_id] = driver
            self.session_metadata[session_id] = {
                'bundle_id': bundle_id,
                'created_at': time.time(),
                'last_activity': time.time()
            }

            # Wait for app to launch
            time.sleep(3)

            # Reverted: no custom Appium driver settings applied during session creation

            return session_id
            
        except Exception as e:
            raise Exception(f"Failed to create session: {str(e)}")
    
    def get_session(self, session_id: str) -> Optional[webdriver.Remote]:
        """Get an existing session by ID"""
        if session_id in self.sessions:
            self.session_metadata[session_id]['last_activity'] = time.time()
            return self.sessions[session_id]
        return None
    
    def close_session(self, session_id: str, terminate_app: bool = False, stop_server: bool = False) -> bool:
        """Close a specific session
        
        Args:
            session_id: The session ID to close
            terminate_app: If True, also terminate the application (default: False)
            stop_server: If True, force stop the Appium server (default: False)
        """
        if session_id in self.sessions:
            bundle_id = None
            if terminate_app and session_id in self.session_metadata:
                bundle_id = self.session_metadata[session_id].get('bundle_id')
            
            try:
                self.sessions[session_id].quit()
                del self.sessions[session_id]
                del self.session_metadata[session_id]
                
                # Optionally terminate the application
                if terminate_app and bundle_id:
                    self._terminate_application(bundle_id)

                # If no sessions remain or stop_server is requested, stop the Appium server
                if not self.sessions or stop_server:
                    self._stop_appium_server()
                    if stop_server:
                        # Ensure it's dead if force requested
                        try:
                            subprocess.run(["pkill", "-f", "appium"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        except Exception:
                            pass
                
                return True
            except Exception:
                # Force cleanup even if quit fails
                if session_id in self.sessions:
                    del self.sessions[session_id]
                if session_id in self.session_metadata:
                    del self.session_metadata[session_id]
                
                # Still try to terminate app if requested
                if terminate_app and bundle_id:
                    self._terminate_application(bundle_id)

                # If no sessions remain or stop_server is requested, stop the Appium server
                if not self.sessions or stop_server:
                    self._stop_appium_server()
                    if stop_server:
                        # Ensure it's dead if force requested
                        try:
                            subprocess.run(["pkill", "-f", "appium"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        except Exception:
                            pass
                
                return True
        return False
    
    def _terminate_application(self, bundle_id: str) -> bool:
        """Terminate an application by bundle ID"""
        try:
            import subprocess
            
            # Map bundle ID to application name for AppleScript
            app_name_map = {
                'com.apple.calculator': 'Calculator',
                'com.apple.TextEdit': 'TextEdit',
                'com.apple.Safari': 'Safari',
                'com.apple.finder': 'Finder'
            }
            
            app_name = app_name_map.get(bundle_id)
            if app_name:
                # Use AppleScript to quit the application
                result = subprocess.run([
                    'osascript', '-e', f'tell application "{app_name}" to quit'
                ], capture_output=True, text=True, timeout=5)
                return result.returncode == 0
            else:
                # Fallback: try to kill by bundle ID
                result = subprocess.run([
                    'pkill', '-f', bundle_id
                ], capture_output=True, text=True, timeout=5)
                return result.returncode == 0
                
        except Exception:
            return False
    
    def list_sessions(self) -> Dict[str, Dict[str, Any]]:
        """List all active sessions with metadata"""
        return {
            session_id: {
                **metadata,
                'is_active': self._is_session_active(session_id)
            }
            for session_id, metadata in self.session_metadata.items()
        }
    
    def cleanup_inactive_sessions(self) -> int:
        """Clean up inactive or stale sessions"""
        inactive_sessions = []
        
        for session_id in list(self.sessions.keys()):
            if not self._is_session_active(session_id):
                inactive_sessions.append(session_id)
        
        for session_id in inactive_sessions:
            self.close_session(session_id)
        
        return len(inactive_sessions)
    
    def _is_session_active(self, session_id: str) -> bool:
        """Check if a session is still active"""
        if session_id not in self.sessions:
            return False
        
        try:
            # Try to get page source as a health check
            self.sessions[session_id].page_source
            return True
        except Exception:
            return False
    
    def wait_for_element(self, session_id: str, by: str, value: str, timeout: int = 10):
        """
        Wait for an element to be present and return it
        
        Args:
            session_id: The session ID
            by: The locator strategy (e.g., AppiumBy.XPATH)
            value: The locator value
            timeout: Maximum time to wait in seconds
            
        Returns:
            WebElement or None if not found
        """
        driver = self.get_session(session_id)
        if not driver:
            raise Exception(f"Session {session_id} not found")
        
        try:
            wait = WebDriverWait(driver, timeout)
            element = wait.until(EC.presence_of_element_located((by, value)))
            return element
        except TimeoutException:
            return None
    
    def get_page_source(self, session_id: str) -> Optional[str]:
        """Get the current page source for a session"""
        driver = self.get_session(session_id)
        if driver:
            try:
                return driver.page_source
            except Exception:
                return None
        return None
    
    def close_all_sessions(self):
        """Close all active sessions"""
        session_ids = list(self.sessions.keys())
        for session_id in session_ids:
            self.close_session(session_id)
        # After all sessions are closed, stop the Appium server we started
        self._stop_appium_server()