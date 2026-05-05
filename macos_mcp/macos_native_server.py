#!/usr/bin/env python3
"""
MacOS Native Automation Server (Market Standard Approach)
Uses direct AppleScript/System Events for robust, system-wide automation.
No external dependencies (Appium/WebDriverAgent) required.
"""

import subprocess
from typing import Dict, Any
from fastmcp import FastMCP

mcp = FastMCP("macos-native-automation")

class NativeAutomation:
    def _run_applescript(self, script: str) -> str:
        """Run raw AppleScript and return stdout."""
        proc = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True
        )
        if proc.returncode != 0:
            raise Exception(f"AppleScript Error: {proc.stderr.strip()}")
        return proc.stdout.strip()

    def launch_app(self, app_name: str) -> Dict[str, Any]:
        """Launch or activate an application."""
        script = f'''
        tell application "{app_name}" to activate
        delay 1
        return true
        '''
        try:
            self._run_applescript(script)
            return {"success": True, "message": f"Activated {app_name}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_ui_tree(self, app_name: str, depth: int = 3) -> Dict[str, Any]:
        """Get a simplified UI tree of the front window of the app."""
        # This script iterates through UI elements to build a JSON-like structure
        # Note: Deep traversal in AppleScript is slow. We limit depth.
        script = f'''
        set appName to "{app_name}"
        
        on buildTree(uiElement, currentDepth, maxDepth)
            if currentDepth > maxDepth then return "{{\\"role\\": \\"max_depth\\"}}"
            
            try
                tell application "System Events"
                    set uiRole to role of uiElement
                    set uiTitle to title of uiElement
                    set uiSubrole to subrole of uiElement
                    
                    -- specific check for actions
                    set canClick to false
                    try
                        if (actions of uiElement whose name is "AXPress") is not {{}} then
                            set canClick to true
                        end if
                    end try
                    
                    set childrenJson to ""
                    if currentDepth < maxDepth then
                        set uiChildren to UI elements of uiElement
                        set childList to {{}}
                        repeat with child in uiChildren
                            set end of childList to my buildTree(child, currentDepth + 1, maxDepth)
                        end repeat
                        
                        -- Join children with commas
                        set oldDelims to AppleScript's text item delimiters
                        set AppleScript's text item delimiters to ","
                        set childrenJson to childList as text
                        set AppleScript's text item delimiters to oldDelims
                    end if
                    
                    set json to "{{\\"role\\": \\"" & uiRole & "\\", \\"title\\": \\"" & uiTitle & "\\", \\"subrole\\": \\"" & uiSubrole & "\\", \\"clickable\\": " & canClick & ", \\"children\\": [" & childrenJson & "]}}"
                    return json
                end tell
            on error
                return "{{\\"error\\": \\"access_denied\\"}}"
            end try
        end buildTree

        tell application "System Events"
            tell process appName
                set frontWindow to window 1
                return my buildTree(frontWindow, 1, {depth})
            end tell
        end tell
        '''
        try:
            # Note: This is a simplified implementation. 
            # Real-world AppleScript JSON building is complex due to escaping.
            # For this MVP, we will return a text description instead which is safer.
            return self._get_ui_description(app_name)
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _get_ui_description(self, app_name: str) -> Dict[str, Any]:
        """Alternative: Get a text-based list of actionable elements."""
        script = f'''
        tell application "System Events"
            tell process "{app_name}"
                set frontWindow to window 1
                
                -- Get all buttons
                set btnList to {{}}
                try
                    set uiButtons to entire contents of frontWindow
                    repeat with uiElem in uiButtons
                        try
                            if role of uiElem is "AXButton" or role of uiElem is "AXTextField" or role of uiElem is "AXStaticText" then
                                set end of btnList to (role of uiElem) & ": " & (title of uiElem) & " [Actions: " & (name of actions of uiElem) & "]"
                            end if
                        end try
                    end repeat
                end try
                
                set oldDelims to AppleScript's text item delimiters
                set AppleScript's text item delimiters to "|"
                set resultText to btnList as text
                set AppleScript's text item delimiters to oldDelims
                return resultText
            end tell
        end tell
        '''
        try:
            output = self._run_applescript(script)
            elements = output.split("|")
            return {"success": True, "elements": elements}
        except Exception as e:
             return {"success": False, "error": str(e)}

    def click_element(self, app_name: str, element_type: str, element_name: str) -> Dict[str, Any]:
        """Click an element by type and name."""
        # element_type examples: button, menu item, text field
        script = f'''
        tell application "System Events"
            tell process "{app_name}"
                set frontWindow to window 1
                try
                    click {element_type} "{element_name}" of frontWindow
                    return "Clicked"
                on error
                    -- Try searching recursively (slower but more robust)
                    try
                        click (first UI element of frontWindow whose role description is "{element_type}" and title is "{element_name}")
                        return "Clicked via recursive search"
                    on error errStr
                        return "Failed: " & errStr
                    end try
                end try
            end tell
        end tell
        '''
        try:
            res = self._run_applescript(script)
            if "Failed" in res:
                 return {"success": False, "error": res}
            return {"success": True, "message": res}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def type_text(self, text: str) -> Dict[str, Any]:
        """Type text using keystrokes."""
        # Escape quotes
        safe_text = text.replace('"', '\\"')
        script = f'''
        tell application "System Events"
            keystroke "{safe_text}"
        end tell
        '''
        try:
            self._run_applescript(script)
            return {"success": True, "message": "Typed text"}
        except Exception as e:
            return {"success": False, "error": str(e)}

native = NativeAutomation()

@mcp.tool
def native_launch_app(app_name: str) -> Dict[str, Any]:
    """Launch or activate an application by name (e.g., 'Calculator', 'Notes')."""
    return native.launch_app(app_name)

@mcp.tool
def native_get_ui_elements(app_name: str) -> Dict[str, Any]:
    """Get a list of interactable UI elements in the front window of the app."""
    return native.get_ui_tree(app_name)

@mcp.tool
def native_click_element(app_name: str, element_type: str, element_name: str) -> Dict[str, Any]:
    """Click a UI element. 
    
    Args:
        app_name: The application name
        element_type: 'button', 'text field', 'checkbox', etc.
        element_name: The text/title of the element (e.g., 'Save', 'Cancel')
    """
    return native.click_element(app_name, element_type, element_name)

@mcp.tool
def native_type_text(text: str) -> Dict[str, Any]:
    """Type text into the currently focused element."""
    return native.type_text(text)

@mcp.tool
def native_run_applescript(script: str) -> Dict[str, Any]:
    """Run raw AppleScript for complex interactions (Menus, File Pickers)."""
    try:
        output = native._run_applescript(script)
        return {"success": True, "output": output}
    except Exception as e:
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    mcp.run()
