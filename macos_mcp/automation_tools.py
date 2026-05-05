"""
MacOS Automation Tools
Core functionality for interacting with macOS applications via Appium
"""

import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Any
import subprocess
import os
from appium.webdriver.common.appiumby import AppiumBy

from accessibility_converter import convert_macos_xml_to_playwright_format
from session_manager import MacOSSessionManager
from pathlib import Path

ROOT_PATH = Path(__file__).parent

class MacOSAutomationTools:
    """Core automation tools for macOS applications"""

    def __init__(self, session_manager: MacOSSessionManager):
        self.session_manager = session_manager

    def _remove_menubar_elements(self, element: ET.Element) -> None:
        """
        Recursively remove all XCUIElementTypeMenuBar elements (and their children)
        from the provided XML element tree.

        This mutates the tree in-place.
        """
        # Work on a static list copy since we'll mutate children
        for child in list(element):
            if child.tag == 'XCUIElementTypeMenuBar':
                # Remove the entire menubar subtree
                element.remove(child)
            else:
                # Recurse into other children
                self._remove_menubar_elements(child)

    def format_page_source_without_menubar(self, page_source: str, to_readable: bool = False) -> str:
        """
        Return a formatted page_source with all XCUIElementTypeMenuBar elements removed.

        Args:
            page_source: Raw XML page source string from Appium
            to_readable: If True, convert to the readable accessibility tree format
                        using element_to_readable_format; otherwise, return filtered XML.

        Returns:
            str: The filtered page source (XML by default, or readable tree if to_readable=True)
        """
        try:
            root = ET.fromstring(page_source)
            self._remove_menubar_elements(root)

            if to_readable:
                return self.element_to_readable_format(root)
            else:
                return ET.tostring(root, encoding='unicode')
        except ET.ParseError as e:
            # If the page_source isn't valid XML, just return the original string
            # so callers can decide how to handle it.
            return page_source

    def get_page_snapshot(self, session_id: str) -> Dict[str, Any]:
        """
        Get a raw snapshot of the current page/application state without any parsing.
        Writes the raw page source to disk and returns it.
        """
        page_source = self.session_manager.get_page_source(session_id)
        if page_source is None:
            raise Exception(f"Could not get page source for session {session_id}")

        # Persist raw page source only
        with open(os.path.join(ROOT_PATH, 'page_source.txt'), 'w', encoding='utf-8') as f_xml:
            f_xml.write(page_source)

        page_source = convert_macos_xml_to_playwright_format(page_source)

        with open(os.path.join(ROOT_PATH, 'accessibility_tree.txt'), 'w', encoding='utf-8') as accessibility_tree:
            accessibility_tree.write(page_source)

        # Prepare metadata and return the raw page source as accessibility_tree
        session_metadata = self.session_manager.session_metadata.get(session_id, {})
        return {
            "session_id": session_id,
            "bundle_id": session_metadata.get('bundle_id', 'unknown'),
            "timestamp": session_metadata.get('last_activity', 0),
            "accessibility_tree": page_source
        }

    def click_element(self, session_id: str, locator_type: str, locator_value: str, timeout: int = 10) -> bool:
        """
        Click an element using various locator strategies

        Args:
            session_id: The session ID
            locator_type: Type of locator (xpath, accessibility_id, etc.)
            locator_value: The locator value
            timeout: Maximum time to wait for element

        Returns:
            bool: True if click was successful
        """
        driver = self.session_manager.get_session(session_id)
        if not driver:
            raise Exception(f"Session {session_id} not found")

        # Map locator types to Appium locator strategies
        locator_map = {
            'xpath': AppiumBy.XPATH,
            'accessibility_id': AppiumBy.ACCESSIBILITY_ID,
            'id': AppiumBy.ID,
            'name': AppiumBy.NAME,
            'class_name': AppiumBy.CLASS_NAME
        }

        if locator_type not in locator_map:
            raise Exception(f"Unsupported locator type: {locator_type}")

        try:
            element = self.session_manager.wait_for_element(
                session_id,
                locator_map[locator_type],
                locator_value,
                timeout
            )

            if element:
                element.click()
                return True
            else:
                raise Exception(f"Element not found: {locator_type}='{locator_value}'")

        except Exception as e:
            raise Exception(f"Failed to click element: {str(e)}")

    def type_text(self, session_id: str, locator_type: str, locator_value: str, text: str, timeout: int = 10) -> bool:
        """
        Type text into an element

        Args:
            session_id: The session ID
            locator_type: Type of locator
            locator_value: The locator value
            text: Text to type
            timeout: Maximum time to wait for element

        Returns:
            bool: True if typing was successful
        """
        driver = self.session_manager.get_session(session_id)
        if not driver:
            raise Exception(f"Session {session_id} not found")

        locator_map = {
            'xpath': AppiumBy.XPATH,
            'accessibility_id': AppiumBy.ACCESSIBILITY_ID,
            'id': AppiumBy.ID,
            'name': AppiumBy.NAME,
            'class_name': AppiumBy.CLASS_NAME
        }

        if locator_type not in locator_map:
            raise Exception(f"Unsupported locator type: {locator_type}")

        try:
            element = self.session_manager.wait_for_element(
                session_id,
                locator_map[locator_type],
                locator_value,
                timeout
            )

            if element:
                # Clear existing text and type new text
                element.clear()
                element.send_keys(text)
                return True
            else:
                raise Exception(f"Element not found: {locator_type}='{locator_value}'")

        except Exception as e:
            raise Exception(f"Failed to type text: {str(e)}")

    def get_element_text(self, session_id: str, locator_type: str, locator_value: str, timeout: int = 10) -> Optional[str]:
        """
        Get text content from an element

        Args:
            session_id: The session ID
            locator_type: Type of locator
            locator_value: The locator value
            timeout: Maximum time to wait for element

        Returns:
            str: Element text or None if not found
        """
        driver = self.session_manager.get_session(session_id)
        if not driver:
            raise Exception(f"Session {session_id} not found")

        locator_map = {
            'xpath': AppiumBy.XPATH,
            'accessibility_id': AppiumBy.ACCESSIBILITY_ID,
            'id': AppiumBy.ID,
            'name': AppiumBy.NAME,
            'class_name': AppiumBy.CLASS_NAME
        }

        if locator_type not in locator_map:
            raise Exception(f"Unsupported locator type: {locator_type}")

        try:
            element = self.session_manager.wait_for_element(
                session_id,
                locator_map[locator_type],
                locator_value,
                timeout
            )

            if element:
                # Try different attributes to get text
                text = element.text
                if not text:
                    text = element.get_attribute('label')
                if not text:
                    text = element.get_attribute('title')
                if not text:
                    text = element.get_attribute('value')
                return text
            else:
                return None

        except Exception as e:
            raise Exception(f"Failed to get element text: {str(e)}")

    def wait_for_element_visible(self, session_id: str, locator_type: str, locator_value: str, timeout: int = 10) -> bool:
        """
        Wait for an element to be visible

        Args:
            session_id: The session ID
            locator_type: Type of locator
            locator_value: The locator value
            timeout: Maximum time to wait

        Returns:
            bool: True if element becomes visible
        """
        locator_map = {
            'xpath': AppiumBy.XPATH,
            'accessibility_id': AppiumBy.ACCESSIBILITY_ID,
            'id': AppiumBy.ID,
            'name': AppiumBy.NAME,
            'class_name': AppiumBy.CLASS_NAME
        }

        if locator_type not in locator_map:
            raise Exception(f"Unsupported locator type: {locator_type}")

        element = self.session_manager.wait_for_element(
            session_id,
            locator_map[locator_type],
            locator_value,
            timeout
        )

        return element is not None

    def wait_for_element(self, session_id: str, locator_type: str, locator_value: str, timeout: int = 10) -> bool:
        """
        Wait for an element to be present (compatibility wrapper used by server tool)

        Args:
            session_id: The session ID
            locator_type: Type of locator (xpath, accessibility_id, id, name, class_name)
            locator_value: The locator value
            timeout: Maximum time to wait in seconds

        Returns:
            bool: True if element is found within timeout
        """
        driver = self.session_manager.get_session(session_id)
        if not driver:
            raise Exception(f"Session {session_id} not found")

        locator_map = {
            'xpath': AppiumBy.XPATH,
            'accessibility_id': AppiumBy.ACCESSIBILITY_ID,
            'id': AppiumBy.ID,
            'name': AppiumBy.NAME,
            'class_name': AppiumBy.CLASS_NAME
        }

        if locator_type not in locator_map:
            raise Exception(f"Unsupported locator type: {locator_type}")

        element = self.session_manager.wait_for_element(
            session_id,
            locator_map[locator_type],
            locator_value,
            timeout
        )
        return element is not None

    def find_bundle_id(self, app_name_or_path: str) -> Optional[str]:
        """
        Find the bundle identifier for a macOS application.

        This attempts multiple strategies:
        1) AppleScript: osascript -e 'id of app "AppName"'
        2) If a .app path is provided, use mdls to read kMDItemCFBundleIdentifier
        3) Use mdfind to locate the .app by name, then mdls to read the bundle id

        Args:
            app_name_or_path: Display name of the app (e.g., "Webex", "Calculator")
                               or a full path to the .app bundle

        Returns:
            The bundle identifier string if found, otherwise None.
        """
        app = app_name_or_path.strip()
        if not app:
            return None

        # Strategy 1: AppleScript by app name
        try:
            result = subprocess.run(
                ['osascript', '-e', f'id of app "{app}"'],
                capture_output=True,
                text=True,
                timeout=5
            )
            bundle_id = result.stdout.strip()
            if result.returncode == 0 and bundle_id:
                return bundle_id
        except Exception:
            pass

        # Strategy 2: If a .app path is provided, use mdls
        try:
            if app.endswith('.app') and os.path.exists(app):
                mdls = subprocess.run(
                    ['mdls', '-name', 'kMDItemCFBundleIdentifier', '-raw', app],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                bundle_id = mdls.stdout.strip()
                if mdls.returncode == 0 and bundle_id and bundle_id != '(null)':
                    return bundle_id
        except Exception:
            pass

        # Strategy 3: Use mdfind to locate the app by name then mdls
        try:
            # Try exact FSName match first (AppName.app)
            mdfind = subprocess.run(
                ['mdfind', f'kMDItemKind="Application" && kMDItemFSName="{app}.app"'],
                capture_output=True,
                text=True,
                timeout=5
            )
            candidate_paths = [p for p in mdfind.stdout.splitlines() if p.strip().endswith('.app')]
            # If no exact match, do a broader search by display name
            if not candidate_paths:
                mdfind = subprocess.run(
                    ['mdfind', f'kMDItemKind="Application" && kMDItemDisplayName="{app}"'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                candidate_paths = [p for p in mdfind.stdout.splitlines() if p.strip().endswith('.app')]

            for path in candidate_paths:
                mdls = subprocess.run(
                    ['mdls', '-name', 'kMDItemCFBundleIdentifier', '-raw', path],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                bundle_id = mdls.stdout.strip()
                if mdls.returncode == 0 and bundle_id and bundle_id != '(null)':
                    return bundle_id
        except Exception:
            pass

        # Not found
        return None

    def find_elements_by_text(self, session_id: str, text: str, exact_match: bool = False) -> List[Dict[str, Any]]:
        """
        Find elements containing specific text

        Args:
            session_id: The session ID
            text: Text to search for
            exact_match: Whether to match text exactly

        Returns:
            List of element information dictionaries
        """
        page_source = self.session_manager.get_page_source(session_id)
        if not page_source:
            raise Exception(f"Could not get page source for session {session_id}")

        try:
            root = ET.fromstring(page_source)
            matching_elements = []

            def search_element(element, path=""):
                # Check various text attributes
                text_attrs = ['title', 'label', 'value', 'identifier']
                element_text = ""

                for attr in text_attrs:
                    attr_value = element.get(attr, '')
                    if attr_value:
                        element_text = attr_value
                        break

                # Check if text matches
                if element_text:
                    if exact_match:
                        matches = element_text == text
                    else:
                        matches = text.lower() in element_text.lower()

                    if matches:
                        matching_elements.append({
                            'element_type': element.tag,
                            'text': element_text,
                            'xpath': self._generate_xpath(element, root),
                            'attributes': dict(element.attrib)
                        })

                # Search children
                for child in element:
                    search_element(child, path + "/" + child.tag)

            search_element(root)
            return matching_elements

        except ET.ParseError as e:
            raise Exception(f"Failed to parse page source XML: {str(e)}")

    def _generate_xpath(self, target_element, root):
        """Generate XPath for an element (simplified version)"""
        # This is a basic implementation - could be enhanced
        tag = target_element.tag
        if tag.startswith('XCUIElementType'):
            tag = tag[15:]  # Remove prefix

        # Try to use unique attributes
        if target_element.get('identifier'):
            return f"//{tag}[@identifier='{target_element.get('identifier')}']"
        elif target_element.get('label'):
            return f"//{tag}[@label='{target_element.get('label')}']"
        elif target_element.get('title'):
            return f"//{tag}[@title='{target_element.get('title')}']"
        else:
            return f"//{tag}"

    def take_screenshot(
        self,
        session_id: str,
        save_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Capture a screenshot of the current application window using Appium's built-in methods.

        Args:
            session_id: The session ID
            save_path: Optional file path to save the screenshot PNG

        Returns:
            Dict with success flag, optional saved path, and base64 PNG data
        """
        driver = self.session_manager.get_session(session_id)
        if not driver:
            return {"success": False, "error": f"Session {session_id} not found"}

        try:
            # Use Appium/WebDriver built-in screenshot method to get base64
            image_base64 = driver.get_screenshot_as_base64()
        except Exception as e:
            return {"success": False, "error": f"Failed to capture screenshot: {str(e)}"}

        # Save to disk via built-in method if requested
        if save_path:
            try:
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                driver.save_screenshot(save_path)
            except Exception as e:
                return {"success": False, "error": f"Failed to save screenshot: {str(e)}"}

        result: Dict[str, Any] = {"success": True, "image_base64": image_base64}
        if save_path:
            result["path"] = save_path
        return result

    def send_shortcut(
        self,
        session_id: str,
        shortcut: Optional[str] = None,
        modifiers: Optional[List[str]] = None,
        key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Synthesize a keyboard shortcut (e.g., Command+C, Ctrl+Shift+P, Option+Down) to the frontmost window
        of the target app. This uses AppleScript via System Events for broad compatibility.

        Args:
            session_id: The Appium session ID
            shortcut: A single string like "command+c", "ctrl+shift+p", "option+down" (case-insensitive)
            modifiers: Optional list of modifiers, e.g., ["command", "shift"]
            key: Optional key name/character, e.g., "c", "v", "p", "down", "up", "left", "right", "return"

        Returns:
            Dict with success flag and a message. On error, includes an error field.

        Notes:
            - Requires accessibility permission for "System Events" to send keystrokes.
            - If a bundleId is known for the session, the app will be activated before sending the keystroke.
            - For special keys (arrows, tab, return, escape), AppleScript "key code" is used.
        """

        def _normalize_modifiers(mods: List[str]) -> List[str]:
            mapping = {
                "command": "command down",
                "cmd": "command down",
                "⌘": "command down",
                "control": "control down",
                "ctrl": "control down",
                "^": "control down",
                "shift": "shift down",
                "⇧": "shift down",
                "option": "option down",
                "alt": "option down",
                "⌥": "option down",
            }
            normalized: List[str] = []
            for m in mods:
                key_m = m.strip().lower()
                if key_m in mapping:
                    if mapping[key_m] not in normalized:
                        normalized.append(mapping[key_m])
            return normalized

        def _parse_shortcut_str(s: str) -> (List[str], str):
            parts = [p.strip() for p in s.replace(" ", "").split("+") if p.strip()]
            if not parts:
                return [], ""
            # Last token treated as key, prior tokens as modifiers
            return parts[:-1], parts[-1]

        def _key_to_applescript(key_name: str) -> Dict[str, Any]:
            # Returns dict with {type: "keystroke"|"keycode", value: <str|int>}
            k = key_name.strip().lower()
            keycode_map = {
                # Arrows
                "left": 123,
                "right": 124,
                "down": 125,
                "up": 126,
                # Navigation
                "tab": 48,
                "return": 36,
                "enter": 76,  # numeric keypad enter; return is common
                "escape": 53,
                "esc": 53,
                "delete": 51,  # backspace
                "backspace": 51,
                "forwarddelete": 117,
                "home": 115,
                "end": 119,
                "pageup": 116,
                "pagedown": 121,
            }
            if k in keycode_map:
                return {"type": "keycode", "value": keycode_map[k]}

            # Single character (letters, numbers, punctuation)
            if len(k) == 1:
                return {"type": "keystroke", "value": k}

            if k == "space" or k == "spacebar":
                return {"type": "keystroke", "value": " "}

            # Fallback to treating unknown multi-char as literal keystroke text
            return {"type": "keystroke", "value": k}

        try:
            if not shortcut and not key:
                return {"success": False,
                        "error": "Provide either 'shortcut' (e.g., 'command+c') or 'key' with 'modifiers'."}

            mods: List[str] = []
            key_name: Optional[str] = None

            if shortcut:
                smods, skey = _parse_shortcut_str(shortcut)
                mods = smods
                key_name = skey
            else:
                mods = modifiers or []
                key_name = key or ""

            if not key_name:
                return {"success": False, "error": "No key provided to send."}

            mods_norm = _normalize_modifiers(mods)
            key_info = _key_to_applescript(key_name)

            # Activate the target application first, if we have bundle_id
            bundle_id = None
            try:
                meta = self.session_manager.session_metadata.get(session_id, {})
                bundle_id = meta.get("bundle_id")
            except Exception:
                bundle_id = None

            applescript_lines: List[str] = []
            if bundle_id:
                applescript_lines.append(f'tell application id "{bundle_id}" to activate')

            using_clause = ""
            if mods_norm:
                using_clause = " using {" + ", ".join(mods_norm) + "}"

            if key_info["type"] == "keycode":
                applescript_lines.append(
                    f'tell application "System Events" to key code {key_info["value"]}{using_clause}')
            else:
                value = key_info["value"]
                # Escape quotes in value
                value_escaped = value.replace('"', '\\"')
                applescript_lines.append(
                    f'tell application "System Events" to keystroke "{value_escaped}"{using_clause}')

            # Execute AppleScript
            try:
                result = subprocess.run(
                    ["osascript"] + sum([['-e', line] for line in applescript_lines], []),
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if result.returncode == 0:
                    return {
                        "success": True,
                        "session_id": session_id,
                        "bundle_id": bundle_id or "unknown",
                        "sent_shortcut": shortcut if shortcut else {"modifiers": mods, "key": key_name},
                        "message": "Shortcut executed via System Events",
                    }
                else:
                    return {
                        "success": False,
                        "error": result.stderr.strip() or "osascript failed",
                        "details": {"script": applescript_lines},
                    }
            except Exception as e:
                return {"success": False, "error": f"Failed to execute shortcut: {str(e)}"}

        except Exception as e:
            return {"success": False, "error": f"Error preparing shortcut: {str(e)}"}

    def run_applescript(self, script: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Execute arbitrary AppleScript code.

        Args:
            script: The AppleScript code to execute
            session_id: Optional session ID to activate the target application before execution

        Returns:
            Dict with success flag, output/error, and details
        """
        try:
            # Activate the target application first, if we have bundle_id and session_id
            bundle_id = None
            pre_script = ""
            if session_id:
                try:
                    meta = self.session_manager.session_metadata.get(session_id, {})
                    bundle_id = meta.get("bundle_id")
                    if bundle_id:
                        pre_script = f'tell application id "{bundle_id}" to activate\n'
                except Exception:
                    pass
            
            full_script = pre_script + script

            result = subprocess.run(
                ["osascript", "-e", full_script],
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            if result.returncode == 0:
                return {
                    "success": True,
                    "output": result.stdout.strip(),
                    "message": "AppleScript executed successfully"
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr.strip() or "osascript failed",
                    "details": {"script": full_script}
                }
        except Exception as e:
            return {"success": False, "error": f"Failed to execute AppleScript: {str(e)}"}
