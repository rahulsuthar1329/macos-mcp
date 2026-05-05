import xml.etree.ElementTree as ET
from typing import List, Optional


class MacOSAccessibilityConverter:
    """Converts macOS native UI XML structure to Playwright-like accessibility format

    This converter transforms macOS accessibility XML (from tools like Appium, UI Recorder, etc.)
    into a clean, hierarchical text format similar to Playwright's accessibility snapshots.

    Features:
    - Semantic role mapping (XCUIElementType -> web accessibility roles)
    - Reference IDs for interactive elements (like Playwright's [ref=X])
    - State information ([disabled], [selected])
    - Hierarchical structure with proper indentation
    - Optional position information
    - Filtering of non-meaningful elements

    Example Usage:
    converter = MacOSAccessibilityConverter()
    accessibility_text = converter.convert_xml_to_accessibility_format(xml_content)
    """

    def __init__(self, include_position_info=False, include_empty_groups=False):
        """Initialize the converter

        Args:
            include_position_info (bool): Include [x=X y=Y] position attributes
            include_empty_groups (bool): Include group elements without text/children
        """
        self.include_position_info = include_position_info
        self.include_empty_groups = include_empty_groups

        # Map XCUIElementType to semantic accessibility roles
        self.element_type_mapping = {
            # Application structure
            'XCUIElementTypeApplication': 'application',
            'XCUIElementTypeWindow': 'window',
            'XCUIElementTypeGroup': 'group',
            'XCUIElementTypeOther': None,  # Skip unless has meaningful content

            # Interactive elements
            'XCUIElementTypeButton': 'button',
            'XCUIElementTypeLink': 'link',
            'XCUIElementTypeTextField': 'textbox',
            'XCUIElementTypeSecureTextField': 'textbox',
            'XCUIElementTypeTextView': 'textbox',
            'XCUIElementTypeSearchField': 'searchbox',
            'XCUIElementTypePopUpButton': 'combobox',
            'XCUIElementTypeComboBox': 'combobox',
            'XCUIElementTypeMenuButton': 'menubutton',
            'XCUIElementTypeCheckBox': 'checkbox',
            'XCUIElementTypeRadioButton': 'radio',
            'XCUIElementTypeSlider': 'slider',
            'XCUIElementTypeSwitch': 'switch',

            # Content elements
            'XCUIElementTypeStaticText': 'text',
            'XCUIElementTypeImage': 'image',
            'XCUIElementTypeWebView': 'webview',
            'XCUIElementTypeScrollView': 'region',
            'XCUIElementTypeProgressIndicator': 'progressbar',

            # Navigation and menus
            'XCUIElementTypeNavigationBar': 'navigation',
            'XCUIElementTypeToolbar': 'toolbar',
            'XCUIElementTypeMenuBar': 'menubar',
            'XCUIElementTypeMenu': 'menu',
            'XCUIElementTypeMenuItem': 'menuitem',
            'XCUIElementTypeMenuBarItem': 'menuitem',
            'XCUIElementTypeStatusItem': 'status',
            'XCUIElementTypeTouchBar': 'toolbar',

            # Lists and trees
            'XCUIElementTypeOutline': 'tree',
            'XCUIElementTypeOutlineRow': 'treeitem',
            'XCUIElementTypeTable': 'table',
            'XCUIElementTypeTableRow': 'row',
            'XCUIElementTypeCell': 'cell',
            'XCUIElementTypeCollectionView': 'grid',

            # Tabs and segments
            'XCUIElementTypeSegmentedControl': 'tablist',
            'XCUIElementTypeTab': 'tab',
            'XCUIElementTypeTabGroup': 'tablist',

            # Layout containers
            'XCUIElementTypeSplitGroup': 'group',
            'XCUIElementTypeScrollArea': 'region',
            'XCUIElementTypeLayoutArea': 'region',
            'XCUIElementTypeLayoutItem': 'group',
        }

        self.ref_counter = 1

    def get_semantic_role(self, element_type: str) -> Optional[str]:
        """Get semantic accessibility role for XCUIElementType"""
        return self.element_type_mapping.get(element_type, 'generic')

    def get_element_text(self, element: ET.Element) -> str:
        """Extract meaningful text content from element attributes

        Priority order: label > title > value > identifier (if not system identifier)
        """
        text_candidates = [
            element.get('label', '').strip(),
            element.get('title', '').strip(),
            element.get('value', '').strip(),
        ]

        # Only use identifier if it's not a system identifier
        identifier = element.get('identifier', '').strip()
        if identifier and not identifier.startswith('_'):
            text_candidates.append(identifier)

        for text in text_candidates:
            if text and text != '':
                return text
        return ''

    def should_include_element(self, element: ET.Element) -> bool:
        """Determine if element should be included in accessibility tree"""
        element_type = element.tag
        role = self.get_semantic_role(element_type)

        # Skip if no role defined
        if role is None:
            return False

        text = self.get_element_text(element)
        enabled = element.get('enabled', 'true') == 'true'  # Default enabled
        has_children = len(list(element)) > 0

        # Always include important structural elements
        always_include = [
            'XCUIElementTypeApplication', 'XCUIElementTypeWindow', 'XCUIElementTypeWebView',
            'XCUIElementTypeMenuBar', 'XCUIElementTypeNavigationBar', 'XCUIElementTypeToolbar'
        ]

        # Always include interactive elements
        interactive_types = [
            'XCUIElementTypeButton', 'XCUIElementTypeLink', 'XCUIElementTypeTextField',
            'XCUIElementTypePopUpButton', 'XCUIElementTypeMenuItem', 'XCUIElementTypeOutlineRow',
            'XCUIElementTypeCheckBox', 'XCUIElementTypeRadioButton', 'XCUIElementTypeSlider',
            'XCUIElementTypeComboBox', 'XCUIElementTypeSearchField', 'XCUIElementTypeTextView',
            'XCUIElementTypeSecureTextField'
        ]

        # Include groups only if they have meaningful content or children
        if element_type == 'XCUIElementTypeGroup':
            return (
                bool(text) or
                (has_children and self.include_empty_groups) or
                any(self.should_include_element(child) for child in element)
            )

        # Include if:
        # 1. Important structural element
        # 2. Interactive element
        # 3. Has meaningful text content
        return (
            element_type in always_include or
            element_type in interactive_types or
            bool(text)
        )

    def get_element_attributes(self, element: ET.Element) -> List[str]:
        """Get accessibility attributes for element (ref IDs, states, etc.)"""
        attributes = []

        # Add reference ID for interactive/targetable elements
        interactive_types = [
            'XCUIElementTypeButton', 'XCUIElementTypeLink', 'XCUIElementTypeTextField',
            'XCUIElementTypePopUpButton', 'XCUIElementTypeMenuItem', 'XCUIElementTypeOutlineRow',
            'XCUIElementTypeSecureTextField', 'XCUIElementTypeTextView', 'XCUIElementTypeCheckBox',
            'XCUIElementTypeRadioButton', 'XCUIElementTypeSlider', 'XCUIElementTypeComboBox',
            'XCUIElementTypeSearchField', 'XCUIElementTypeSwitch'
        ]

        if element.tag in interactive_types:
            attributes.append(f'[ref={self.ref_counter}]')
            self.ref_counter += 1

        # Add state information
        enabled = element.get('enabled', 'true')
        selected = element.get('selected', 'false')

        if enabled == 'false':
            attributes.append('[disabled]')
        if selected == 'true':
            attributes.append('[selected]')

        # Add position info if requested (useful for debugging/automation)
        if self.include_position_info:
            x = element.get('x')
            y = element.get('y')
            width = element.get('width')
            height = element.get('height')
            if x and y:
                if width and height:
                    attributes.append(f'[x={x} y={y} w={width} h={height}]')
                else:
                    attributes.append(f'[x={x} y={y}]')

        return attributes

    def convert_element_to_accessibility_line(self, element: ET.Element, depth: int = 0) -> List[str]:
        """Convert XML element to accessibility format lines recursively"""
        lines = []

        if not self.should_include_element(element):
            # Still process children even if we skip this element
            for child in element:
                lines.extend(self.convert_element_to_accessibility_line(child, depth))
            return lines

        # Create indentation for hierarchy
        indent = '  ' * depth

        # Get semantic role
        # role = self.get_semantic_role(element.tag)
        role = element.tag

        # Get text content
        text = self.get_element_text(element)

        # Get attributes
        attributes = self.get_element_attributes(element)

        # Build the accessibility line
        line_parts = [f'{indent}- {role}']

        if text:
            line_parts.append(f'"{text}"')

        if attributes:
            line_parts.extend(attributes)

        line = ' '.join(line_parts)
        lines.append(line)

        # Process children recursively
        children = list(element)
        if children:
            for child in children:
                child_lines = self.convert_element_to_accessibility_line(child, depth + 1)
                lines.extend(child_lines)

        return lines

    def convert_xml_to_accessibility_format(self, xml_content: str) -> str:
        """Convert complete XML to Playwright-like accessibility format

        Args:
            xml_content (str): Raw XML content from macOS accessibility dump

        Returns:
            str: Formatted accessibility tree
        """
        try:
            # Parse XML
            root = ET.fromstring(xml_content)

            # Reset reference counter for each conversion
            self.ref_counter = 1

            # Convert to accessibility lines
            lines = self.convert_element_to_accessibility_line(root)

            return '\n'.join(lines)

        except ET.ParseError as e:
            return f"Error parsing XML: {e}"

    def convert_xml_file_to_accessibility_format(self, xml_file_path: str) -> str:
        """Convert XML file to accessibility format

        Args:
            xml_file_path (str): Path to XML file

        Returns:
            str: Formatted accessibility tree or error message
        """
        try:
            with open(xml_file_path, 'r', encoding='utf-8') as file:
                xml_content = file.read()
            return self.convert_xml_to_accessibility_format(xml_content)
        except FileNotFoundError:
            return f"Error: File {xml_file_path} not found"
        except Exception as e:
            return f"Error reading file: {e}"

    def save_accessibility_format_to_file(self, xml_content: str, output_path: str) -> bool:
        """Convert XML and save accessibility format to file

        Args:
            xml_content (str): Raw XML content
            output_path (str): Path for output file

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            accessibility_format = self.convert_xml_to_accessibility_format(xml_content)
            with open(output_path, 'w', encoding='utf-8') as file:
                file.write(accessibility_format)
            return True
        except Exception as e:
            print(f"Error saving file: {e}")
            return False


def convert_macos_xml_to_playwright_format(xml_content: str, include_positions: bool = False) -> str:
    """Convenience function to convert macOS XML to Playwright-like format

    Args:
        xml_content (str): Raw XML from macOS accessibility tools
        include_positions (bool): Whether to include position information

    Returns:
        str: Playwright-like accessibility format
    """
    converter = MacOSAccessibilityConverter(include_position_info=include_positions)
    return converter.convert_xml_to_accessibility_format(xml_content)


def convert_macos_xml_file_to_playwright_format(xml_file_path: str, output_file_path: Optional[str] = None) -> str:
    """Convert macOS XML file to Playwright format

    Args:
        xml_file_path (str): Path to input XML file
        output_file_path (str, optional): Path to save output file

    Returns:
        str: Playwright-like accessibility format
    """
    converter = MacOSAccessibilityConverter()
    result = converter.convert_xml_file_to_accessibility_format(xml_file_path)

    if output_file_path and not result.startswith("Error"):
        try:
            with open(output_file_path, 'w', encoding='utf-8') as file:
                file.write(result)
            print(f"Accessibility format saved to: {output_file_path}")
        except Exception as e:
            print(f"Error saving output file: {e}")

    return result


if __name__ == "__main__":
    # Example usage
    print("MacOS to Playwright Accessibility Converter")
    print("Usage examples:")
    print("1. converter = MacOSAccessibilityConverter()")
    print("2. result = converter.convert_xml_to_accessibility_format(xml_content)")
    print("3. Or use: convert_macos_xml_to_playwright_format(xml_content)")
