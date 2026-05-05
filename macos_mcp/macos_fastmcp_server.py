#!/usr/bin/env python3
"""
MacOS FastMCP Server
FastMCP server for macOS application automation using Appium
"""

import json
from typing import Optional, Dict, Any
from fastmcp import FastMCP

from session_manager import MacOSSessionManager
from automation_tools import MacOSAutomationTools

mcp = FastMCP("macos-automation")

session_manager = MacOSSessionManager()
automation_tools = MacOSAutomationTools(session_manager)


@mcp.tool
def macos_create_session(bundle_id: str, session_id: Optional[str] = None) -> Dict[str, Any]:
    """Create a new Appium session for a macOS application.

    Args:
        bundle_id: Bundle ID of the macOS application (e.g., 'com.apple.calculator')
        session_id: Optional custom session ID. If not provided, a UUID will be generated.

    Returns:
        Dictionary containing session information
    """
    try:
        created_session_id = session_manager.create_session(bundle_id, session_id)
        return {
            "success": True,
            "session_id": created_session_id,
            "bundle_id": bundle_id,
            "message": f"Session created successfully with ID: {created_session_id}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to create session: {str(e)}"
        }


@mcp.tool
def macos_close_session(session_id: str, terminate_app: bool = False, stop_server: bool = False) -> Dict[str, Any]:
    """Close an existing Appium session.

    Args:
        session_id: ID of the session to close
        terminate_app: Whether to also terminate the application
        stop_server: Whether to force stop the Appium server

    Returns:
        Dictionary containing closure status
    """
    try:
        success = session_manager.close_session(session_id, terminate_app=terminate_app, stop_server=stop_server)
        if success:
            return {
                "success": True,
                "session_id": session_id,
                "message": f"Session {session_id} closed successfully",
                "app_terminated": terminate_app,
                "server_stopped": stop_server
            }
        else:
            return {
                "success": False,
                "error": f"Session {session_id} not found"
            }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to close session: {str(e)}"
        }


@mcp.tool
def macos_list_sessions() -> Dict[str, Any]:
    """List all active Appium sessions.

    Returns:
        Dictionary containing all active sessions
    """
    try:
        sessions = session_manager.list_sessions()
        return {
            "success": True,
            "sessions": sessions,
            "count": len(sessions)
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to list sessions: {str(e)}"
        }


@mcp.tool
def macos_get_page_snapshot(session_id: str) -> Dict[str, Any]:
    """Get a readable snapshot of the current application state (accessibility tree).

    Args:
        session_id: ID of the session

    Returns:
        Dictionary containing the accessibility tree snapshot
    """
    try:
        # Use automation_tools to fetch and convert the page source to a readable tree,
        # with menubar elements removed. This returns a structured dict.
        snapshot = automation_tools.get_page_snapshot(session_id)
        return {
            "success": True,
            "session_id": snapshot.get("session_id", session_id),
            "bundle_id": snapshot.get("bundle_id", "unknown"),
            "timestamp": snapshot.get("timestamp", 0),
            "accessibility_tree": snapshot.get("accessibility_tree", "")
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to get page snapshot: {str(e)}"
        }


@mcp.tool
def macos_click_element(
    session_id: str,
    locator_type: str,
    locator_value: str,
    timeout: int = 10
) -> Dict[str, Any]:
    """Click an element in the macOS application.

    Args:
        session_id: ID of the session
        locator_type: Type of locator to use (xpath, accessibility_id, id, name, class_name)
        locator_value: Value of the locator
        timeout: Maximum time to wait for element (seconds)

    Returns:
        Dictionary containing click action result
    """
    try:
        success = automation_tools.click_element(session_id, locator_type, locator_value, timeout)
        if success:
            return {
                "success": True,
                "session_id": session_id,
                "action": "click",
                "locator_type": locator_type,
                "locator_value": locator_value,
                "message": "Element clicked successfully"
            }
        else:
            return {
                "success": False,
                "error": "Failed to click element"
            }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to click element: {str(e)}"
        }


@mcp.tool
def macos_type_text(
    session_id: str,
    locator_type: str,
    locator_value: str,
    text: str,
    timeout: int = 10
) -> Dict[str, Any]:
    """Type text into an element in the macOS application.

    Args:
        session_id: ID of the session
        locator_type: Type of locator to use (xpath, accessibility_id, id, name, class_name)
        locator_value: Value of the locator
        text: Text to type into the element
        timeout: Maximum time to wait for element (seconds)

    Returns:
        Dictionary containing text input result
    """
    try:
        success = automation_tools.type_text(session_id, locator_type, locator_value, text, timeout)
        if success:
            return {
                "success": True,
                "session_id": session_id,
                "action": "type_text",
                "locator_type": locator_type,
                "locator_value": locator_value,
                "text": text,
                "message": f"Text '{text}' typed successfully"
            }
        else:
            return {
                "success": False,
                "error": "Failed to type text"
            }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to type text: {str(e)}"
        }


@mcp.tool
def macos_wait_for_element(
    session_id: str,
    locator_type: str,
    locator_value: str,
    timeout: int = 10
) -> Dict[str, Any]:
    """Wait for an element to be visible in the macOS application.

    Args:
        session_id: ID of the session
        locator_type: Type of locator to use (xpath, accessibility_id, id, name, class_name)
        locator_value: Value of the locator
        timeout: Maximum time to wait for element (seconds)

    Returns:
        Dictionary containing element visibility result
    """
    try:
        success = automation_tools.wait_for_element(session_id, locator_type, locator_value, timeout)
        if success:
            return {
                "success": True,
                "session_id": session_id,
                "action": "wait_for_element",
                "locator_type": locator_type,
                "locator_value": locator_value,
                "timeout": timeout,
                "message": "Element found and is visible"
            }
        else:
            return {
                "success": False,
                "error": "Element not found within timeout"
            }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to wait for element: {str(e)}"
        }


@mcp.tool
def macos_send_shortcut(
    session_id: str,
    shortcut: Optional[str] = None,
    modifiers: Optional[list] = None,
    key: Optional[str] = None,
) -> Dict[str, Any]:
    """Send a keyboard shortcut to the target application window for the given session.

    Examples:
      - shortcut="command+c"
      - shortcut="ctrl+shift+p"
      - modifiers=["option"], key="down"

    Args:
        session_id: ID of the session
        shortcut: Single string of modifiers and key (e.g., "command+c")
        modifiers: Optional list of modifiers (e.g., ["command", "shift"]) when not using 'shortcut'
        key: Optional key name/character (e.g., "c", "v", "p", "down")

    Returns:
        Dictionary containing result of executing the shortcut.
    """
    try:
        result = automation_tools.send_shortcut(session_id, shortcut, modifiers, key)
        return result
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to send shortcut: {str(e)}"
        }


@mcp.tool
def macos_run_applescript(
    script: str,
    session_id: Optional[str] = None
) -> Dict[str, Any]:
    """Execute arbitrary AppleScript code.
    
    Useful for interacting with system UI elements (file pickers, menus, dialogs)
    that are not accessible via standard Appium commands.
    
    Args:
        script: The AppleScript code to execute.
        session_id: Optional session ID. If provided, the target application
                    will be activated before running the script.
    
    Returns:
        Dictionary containing execution result and output.
    """
    try:
        result = automation_tools.run_applescript(script, session_id)
        return result
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to run AppleScript: {str(e)}"
        }


@mcp.tool
def macos_get_element_text(
    session_id: str,
    locator_type: str,
    locator_value: str,
    timeout: int = 10
) -> Dict[str, Any]:
    """Get text content from an element in the macOS application.

    Args:
        session_id: ID of the session
        locator_type: Type of locator to use (xpath, accessibility_id, id, name, class_name)
        locator_value: Value of the locator
        timeout: Maximum time to wait for element (seconds)

    Returns:
        Dictionary containing element text content
    """
    try:
        text = automation_tools.get_element_text(session_id, locator_type, locator_value, timeout)
        if text is not None:
            return {
                "success": True,
                "session_id": session_id,
                "action": "get_element_text",
                "locator_type": locator_type,
                "locator_value": locator_value,
                "text": text,
                "message": f"Element text: {text}"
            }
        else:
            return {
                "success": False,
                "error": "Failed to get element text"
            }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to get element text: {str(e)}"
        }


@mcp.tool
def macos_find_elements_by_text(
    session_id: str,
    text: str,
    exact_match: bool = False
) -> Dict[str, Any]:
    """Find elements containing specific text in the macOS application.

    Args:
        session_id: ID of the session
        text: Text to search for
        exact_match: Whether to match text exactly

    Returns:
        Dictionary containing found elements
    """
    try:
        elements = automation_tools.find_elements_by_text(session_id, text, exact_match)
        return {
            "success": True,
            "session_id": session_id,
            "action": "find_elements_by_text",
            "search_text": text,
            "exact_match": exact_match,
            "elements": elements,
            "count": len(elements) if elements else 0
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to find elements by text: {str(e)}"
        }


@mcp.tool
def macos_find_bundle_id(app_name_or_path: str) -> Dict[str, Any]:
    """Find the bundle identifier of a macOS application given a name or a .app path.

    Args:
        app_name_or_path: App display name (e.g., 'Webex') or full .app path (e.g., '/Applications/Webex.app').

    Returns:
        Dictionary containing the discovered bundle_id, if found.
    """
    try:
        bundle_id = automation_tools.find_bundle_id(app_name_or_path)
        if bundle_id:
            return {
                "success": True,
                "bundle_id": bundle_id,
            }
        else:
            return {
                "success": False,
                "error": "Bundle ID not found. Try passing the app's display name (e.g., 'Webex') or the full /Applications/... path."
            }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to find bundle id: {str(e)}"
        }


@mcp.tool
def macos_get_screenshot(
    session_id: str,
    save_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Capture a screenshot from the current application window.

    Args:
        session_id: ID of the session
        save_path: Optional file path to save the screenshot PNG

    Returns:
        Dictionary containing screenshot result (base64 PNG and optional path)
    """
    try:
        return automation_tools.take_screenshot(session_id, save_path)
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to get screenshot: {str(e)}"
        }


# Add a resource for session information
@mcp.resource("session://{session_id}")
def get_session_info(session_id: str) -> str:
    """Get detailed information about a specific session.

    Args:
        session_id: ID of the session to get information for

    Returns:
        JSON string containing session details
    """
    sessions = session_manager.list_sessions()
    session_info = sessions.get(session_id)
    if session_info:
        return json.dumps(session_info, indent=2)
    else:
        return f"Session {session_id} not found"


# Add a prompt for automation guidance
@mcp.prompt()
def automation_guidance(app_name: str = "Calculator") -> str:
    """Generate guidance for automating a macOS application.

    Args:
        app_name: Name of the application to automate

    Returns:
        Guidance prompt for application automation
    """
    return f"""
You are helping to automate the {app_name} application on macOS. Here's a step-by-step approach:

1. **Create Session**: Use `macos_create_session` with the appropriate bundle ID
2. **Get Page Snapshot**: Use `macos_get_page_snapshot` to see available UI elements
3. **Interact with Elements**: Use `macos_click_element` or `macos_type_text` to interact
4. **Verify Actions**: Use `macos_get_element_text` to verify results
5. **Clean Up**: Use `macos_close_session` when done

Common bundle IDs:
- Calculator: com.apple.calculator
- TextEdit: com.apple.TextEdit
- Safari: com.apple.Safari
- Finder: com.apple.finder

Remember to always get a page snapshot first to understand the UI structure before attempting interactions.
You can also capture screenshots with `macos_get_screenshot`.
"""


if __name__ == "__main__":
    mcp.run()
