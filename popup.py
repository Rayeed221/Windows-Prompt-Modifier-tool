# popup.py
"""
Ollama Stream Popup Library
A customizable popup window for streaming Ollama API responses with blur effects and rounded corners.
"""

import sys
import json
import threading
import requests
import tkinter as tk
from tkinter import scrolledtext
import ctypes
import ctypes.wintypes
import platform
import re
import time
import os
from typing import Optional, Callable, Dict, Any, List


# Windows ctypes structures defined at module level
class ACCENTPOLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("Flags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint),
        ("AnimationId", ctypes.c_int)
    ]


class WINCOMPATTRDATA(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.c_void_p),
        ("SizeOfData", ctypes.c_size_t)
    ]


class WindowEffects:
    """Windows-specific visual effects handler"""
    
    def __init__(self):
        if platform.system() == 'Windows':
            self.user32 = ctypes.windll.user32
            self.gdi32 = ctypes.windll.gdi32
        else:
            self.user32 = None
            self.gdi32 = None
    
    @staticmethod
    def is_windows():
        return platform.system() == 'Windows'
    
    def enable_blur(self, hwnd):
        """
        Enable Windows blur behind - using the exact working implementation
        """
        if not self.is_windows() or not self.user32:
            return False
            
        try:
            # Use the exact working configuration
            accent = ACCENTPOLICY(3, 0, 0, 0)  # 3 = ACCENT_ENABLE_BLURBEHIND
            
            data = WINCOMPATTRDATA(
                19,  # WCA_ACCENT_POLICY
                ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p),
                ctypes.sizeof(accent)
            )
            
            self.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(data))
            return True
        except Exception as e:
            print(f"Failed to enable blur: {e}")
            return False
    
    def set_rounded_corners(self, hwnd, radius, width, height):
        """
        Apply rounded corners to window
        
        Args:
            hwnd: Window handle
            radius: Corner radius in pixels
            width: Window width
            height: Window height
        """
        if not self.is_windows() or not self.gdi32:
            return False
        
        try:
            # CreateRoundRectRgn parameters: left, top, right, bottom, ellipse_width, ellipse_height
            # For proper rounded corners, we need to add 1 to width/height and use radius*2 for ellipse
            region = self.gdi32.CreateRoundRectRgn(0, 0, width + 1, height + 1, radius * 2, radius * 2)
            if region:
                result = self.user32.SetWindowRgn(hwnd, region, True)
                # Don't delete the region - Windows owns it after SetWindowRgn
                return result != 0
            return False
        except Exception as e:
            print(f"Failed to set rounded corners: {e}")
            return False
    
    def get_cursor_position(self):
        """Get current cursor position"""
        if not self.is_windows() or not self.user32:
            return None, None
        
        try:
            pt = ctypes.wintypes.POINT()
            self.user32.GetCursorPos(ctypes.byref(pt))
            return pt.x, pt.y
        except:
            return None, None


class OllamaStreamPopup:
    """Main library class for Ollama streaming popup"""
    
    DEFAULT_CONFIG = {
        'url': 'http://localhost:11434/api/generate',
        'model': 'qwen2.5:3b',
        'window_width': 400,
        'window_height': 270,
        'window_x': None,  # None = use cursor position
        'window_y': None,  # None = use cursor position
        'bg_color': 'black',  # Use 'black' for best blur effect
        'fg_color': 'white',  # White text for contrast
        'font_family': 'Courier New',
        'font_size': 12,
        'blur_enabled': True,
        'rounded_corners': True,
        'corner_radius': 70,
        'topmost': True,
        'borderless': True,
        'resizable': True,
        'follow_cursor': False,  # Show at cursor position
        'transparency': 0.85  # Window transparency (0.0-1.0)
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the popup with optional configuration
        
        Args:
            config: Dictionary with configuration options
        """
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}
        self.root = None
        self.output = None
        self.stream_thread = None
        self.is_streaming = False
        self.on_complete_callback = None
        self.on_error_callback = None
        self.window_effects = WindowEffects()
        
        # Collapsible sections system
        self.sections = []  # List of section data
        self.current_section = None
        self.function_calls = []  # Log of function calls
        self.last_section_time = time.time()
        self.section_delay = 2.0  # 2 second delay
        
    def _set_window_position(self):
        """Determine and set window position based on configuration"""
        # Use cursor position if follow_cursor is enabled and no position specified
        if self.config['follow_cursor'] and (self.config['window_x'] is None or self.config['window_y'] is None):
            cursor_x, cursor_y = self.window_effects.get_cursor_position()
            if cursor_x is not None and cursor_y is not None:
                self.config['window_x'] = cursor_x + 20  # Offset slightly from cursor
                self.config['window_y'] = cursor_y + 20
        
        # Set default position if still None
        if self.config['window_x'] is None:
            self.config['window_x'] = 400
        if self.config['window_y'] is None:
            self.config['window_y'] = 270
    
    def _setup_borderless_window(self):
        """Setup borderless window features including draggability and title bar"""
        self._create_title_bar()
        self._make_draggable()
    
    def _add_hover_effect(self, widget, enter_color, leave_color):
        """Add hover effect to a widget"""
        widget.bind('<Enter>', lambda e: widget.config(bg=enter_color))
        widget.bind('<Leave>', lambda e: widget.config(bg=leave_color))
        
    def create_window(self):
        """Create and configure the main window"""
        self.root = tk.Tk()
        self.root.title("Modifying your prompt")
        
        # Determine window position
        self._set_window_position()
        
        # Window geometry
        geometry = f"{self.config['window_width']}x{self.config['window_height']}"
        geometry += f"+{self.config['window_x']}+{self.config['window_y']}"
        self.root.geometry(geometry)
        
        # Window attributes
        if self.config['borderless']:
            self.root.overrideredirect(True)
        
        if self.config['topmost']:
            self.root.attributes("-topmost", True)
        
        # Set transparency
        self.root.attributes('-alpha', self.config['transparency'])
        
        # Background color - use black for best blur effect
        self.root.configure(bg=self.config['bg_color'])
        
        # Setup borderless window features
        if self.config['borderless']:
            self._setup_borderless_window()
        
        # Create main content area
        self._create_content_area()
        
        # Bind resize event to reapply rounded corners
        self.root.bind('<Configure>', self._on_window_resize)
        
        # Ensure window is initialized before applying effects
        self.root.update_idletasks()
        
        if WindowEffects.is_windows():
            # Force window to render completely before applying effects
            self.root.update()
            
            hwnd = self._get_window_handle()
            if hwnd:
                # Apply blur effect first
                if self.config['blur_enabled']:
                    self.window_effects.enable_blur(hwnd)
                
                # Apply rounded corners with a slight delay to ensure window is fully rendered
                if self.config['rounded_corners']:
                    def apply_corners():
                        # Get actual window dimensions in case they changed
                        actual_width = self.root.winfo_width()
                        actual_height = self.root.winfo_height()
                        self.window_effects.set_rounded_corners(
                            hwnd,
                            self.config['corner_radius'],
                            actual_width,
                            actual_height
                        )
                    
                    # Apply immediately and also after a short delay
                    apply_corners()
                    self.root.after(100, apply_corners)
    
    def _create_title_bar(self):
        """Create custom title bar for borderless window"""
        # Semi-transparent title bar
        self.title_bar = tk.Frame(self.root, bg='black', height=30)
        self.title_bar.pack(fill='x', side='top')
        
        # Title label
        title_label = tk.Label(
            self.title_bar,
            text="Generating your Modified Prompt",
            bg='black',
            fg='white',
            font=(self.config['font_family'], 10, 'bold')
        )
        title_label.pack(side='left', padx=10, pady=5)
        
        # Close button
        close_btn = tk.Button(
            self.title_bar,
            text='✕',
            bg='black',
            fg='white',
            bd=0,
            font=(self.config['font_family'], 12),
            command=self.close_window,
            cursor='hand2',
            activebackground='red',
            activeforeground='white'
        )
        close_btn.pack(side='right', padx=5)
        
        # Hover effect for close button
        close_btn.bind('<Enter>', lambda e: close_btn.config(fg='red'))
        close_btn.bind('<Leave>', lambda e: close_btn.config(fg='white'))
        
        # Minimize button
        min_btn = tk.Button(
            self.title_bar,
            text='─',
            bg='black',
            fg='white',
            bd=0,
            font=(self.config['font_family'], 12),
            command=self.minimize_window,
            cursor='hand2',
            activebackground='gray',
            activeforeground='white'
        )
        min_btn.pack(side='right', padx=5)
        
        # Hover effect for minimize button
        min_btn.bind('<Enter>', lambda e: min_btn.config(fg='gray'))
        min_btn.bind('<Leave>', lambda e: min_btn.config(fg='white'))
        
        return self.title_bar
    
    def _create_content_area(self):
        """Create the main content area with scrolled text"""
        # Create frame for content with transparent background
        content_frame = tk.Frame(self.root, bg=self.config['bg_color'])
        content_frame.pack(fill='both', expand=True, padx=10, pady=(5, 10))
        
        # Create scrolled text widget with transparent-ish background
        self.output = scrolledtext.ScrolledText(
            content_frame,
            wrap='word',
            bg=self.config['bg_color'],
            fg=self.config['fg_color'],
            font=(self.config['font_family'], self.config['font_size']),
            bd=0,
            highlightthickness=0,
            insertbackground=self.config['fg_color'],
            relief='flat',
            padx=5,
            pady=5
        )
        self.output.pack(fill='both', expand=True)
        self.output.configure(state='disabled')
        
        # Style the scrollbar for better visibility
        if WindowEffects.is_windows():
            self.output.vbar.config(
                bg='gray20',
                troughcolor='black',
                width=8,
                bd=0,
                activebackground='gray40'
            )
        
    
    
    def _get_window_handle(self):
        """Get the current window handle"""
        try:
            hwnd = self.root.winfo_id()
            parent_hwnd = self.window_effects.user32.GetParent(hwnd)
            return parent_hwnd if parent_hwnd else hwnd
        except:
            return self.root.winfo_id() if self.root else None
    
    def _make_draggable(self):
        """Make the window draggable - simplified version"""
        def start_move(event):
            self.root.x = event.x
            self.root.y = event.y

        def on_move(event):
            deltax = event.x - self.root.x
            deltay = event.y - self.root.y
            x = self.root.winfo_x() + deltax
            y = self.root.winfo_y() + deltay
            self.root.geometry(f"+{x}+{y}")

        # Only bind to title bar to avoid conflicts
        if hasattr(self, 'title_bar'):
            self.title_bar.bind('<Button-1>', start_move)
            self.title_bar.bind('<B1-Motion>', on_move)
            print("Dragging bound to title bar")  # Debug
        else:
            print("No title bar found for dragging")  # Debug
    
    def _on_window_resize(self, event):
        """Handle window resize to maintain rounded corners"""
        # Only handle resize for the main window, not child widgets
        if event.widget == self.root and self.config['rounded_corners'] and WindowEffects.is_windows():
            # Small delay to ensure resize is complete
            self.root.after(50, self._reapply_rounded_corners)
    
    def _reapply_rounded_corners(self):
        """Reapply rounded corners after window resize"""
        try:
            hwnd = self._get_window_handle()
            if hwnd:
                actual_width = self.root.winfo_width()
                actual_height = self.root.winfo_height()
                self.window_effects.set_rounded_corners(
                    hwnd,
                    self.config['corner_radius'],
                    actual_width,
                    actual_height
                )
        except Exception as e:
            pass  # Silently handle any errors
    
    def _detect_and_process_content(self, text: str):
        """Detect function calls and new agent sections in streaming text"""
        current_time = time.time()
        
        # Detect function calls - patterns like function_name(...) or <function_calls>
        function_patterns = [
            r'<function_calls>.*?</invoke>',
            r'<invoke name="([^"]+)"',
            r'(\w+)\s*\([^)]*\)\s*{',  # JavaScript/Python function calls
            r'def\s+(\w+)\s*\(',       # Python function definitions
        ]
        
        # Check for function calls
        for pattern in function_patterns:
            matches = re.findall(pattern, text, re.DOTALL)
            for match in matches:
                function_name = match if isinstance(match, str) else match[0] if match else "Unknown"
                self._log_function_call(function_name, current_time)
        
        # Detect new agent sections (when there's been enough time since last section)
        if current_time - self.last_section_time > self.section_delay:
            self._start_new_section(current_time)
    
    def _log_function_call(self, function_name: str, timestamp: float):
        """Log a function call with timestamp"""
        call_info = {
            'name': function_name,
            'timestamp': timestamp,
            'args': 'detected'
        }
        self.function_calls.append(call_info)
        
        # Create collapsible section for function call if not in current section
        if not self.current_section or self.current_section.get('type') != 'function':
            self._create_function_section(call_info)
    
    def _start_new_section(self, timestamp: float):
        """Start a new collapsible section"""
        # Close previous section if exists
        if self.current_section:
            self._close_current_section()
        
        # Create new section
        section_id = f"section_{len(self.sections)}"
        self.current_section = {
            'id': section_id,
            'type': 'agent_output',
            'timestamp': timestamp,
            'collapsed': False,
            'content_start': self.output.index(tk.END) if self.output else "1.0"
        }
        self.sections.append(self.current_section)
        self.last_section_time = timestamp
    
    def _create_function_section(self, call_info: Dict):
        """Create a collapsible section for function calls"""
        if not self.output:
            return
            
        # Close current section if exists
        if self.current_section:
            self._close_current_section()
            
        section_id = f"func_{len(self.sections)}"
        self.current_section = {
            'id': section_id,
            'type': 'function',
            'function_name': call_info['name'],
            'timestamp': call_info['timestamp'],
            'collapsed': False,
            'content_start': self.output.index(tk.END)
        }
        self.sections.append(self.current_section)
        
        # Add visual function call header
        self._add_section_header(f"🔧 {call_info['name']}()", 'function')
    
    def _close_current_section(self):
        """Close and make current section collapsible"""
        if not self.current_section or not self.output:
            return
            
        # Mark end position
        self.current_section['content_end'] = self.output.index(tk.END)
        
        # Auto-collapse after delay
        if self.current_section.get('type') == 'agent_output':
            self.root.after(int(self.section_delay * 1000), 
                          lambda: self._collapse_section(self.current_section['id']))
    
    def _add_section_header(self, title: str, section_type: str):
        """Add a styled section header with green outline"""
        if not self.output:
            return
            
        self.output.configure(state='normal')
        
        # Add section header with green styling
        header_text = f"\n┌─ {title} ─┐\n"
        start_pos = self.output.index(tk.END)
        self.output.insert(tk.END, header_text)
        end_pos = self.output.index(tk.END)
        
        # Configure green outline styling
        self.output.tag_add(f"header_{section_type}", start_pos, end_pos)
        self.output.tag_config(f"header_{section_type}", 
                              foreground='#00ff00',  # Green color
                              font=(self.config['font_family'], self.config['font_size'], 'bold'))
        
        self.output.configure(state='disabled')
    
    def _collapse_section(self, section_id: str):
        """Collapse a section to show only its header/keyword"""
        section = next((s for s in self.sections if s['id'] == section_id), None)
        if not section or not self.output or section.get('collapsed'):
            return
            
        # Mark as collapsed
        section['collapsed'] = True
        
        # Replace content with collapsed keyword
        keyword = self._get_section_keyword(section)
        self._replace_section_content(section, f"▶ {keyword}")
    
    def _get_section_keyword(self, section: Dict) -> str:
        """Generate keyword for collapsed section"""
        if section['type'] == 'function':
            return f"FUNC: {section.get('function_name', 'Unknown')}"
        elif section['type'] == 'agent_output':
            return f"AGENT: Output #{section['id'].split('_')[1]}"
        return "SECTION"
    
    def _replace_section_content(self, section: Dict, replacement: str):
        """Replace section content with collapsed view"""
        if not self.output:
            return
            
        try:
            start = section.get('content_start', '1.0')
            end = section.get('content_end', tk.END)
            
            self.output.configure(state='normal')
            self.output.delete(start, end)
            self.output.insert(start, replacement)
            
            # Style the collapsed section with green outline
            tag_name = f"collapsed_{section['id']}"
            self.output.tag_add(tag_name, start, f"{start}+{len(replacement)}c")
            self.output.tag_config(tag_name,
                                 foreground='#00ff00',
                                 background='#1a1a1a',
                                 relief='solid',
                                 borderwidth=1,
                                 font=(self.config['font_family'], self.config['font_size'], 'bold'))
            
            # Make clickable to expand
            self.output.tag_bind(tag_name, '<Button-1>', 
                               lambda e: self._expand_section(section['id']))
            self.output.tag_config(tag_name, cursor='hand2')
            
            self.output.configure(state='disabled')
        except tk.TclError:
            pass  # Handle any text widget errors gracefully
    
    def _expand_section(self, section_id: str):
        """Expand a collapsed section"""
        section = next((s for s in self.sections if s['id'] == section_id), None)
        if not section or not section.get('collapsed'):
            return
            
        # Mark as expanded
        section['collapsed'] = False
        
        # TODO: Restore original content (would need to store it)
        # For now, just show expanded indicator
        self._replace_section_content(section, f"▼ {self._get_section_keyword(section)} [EXPANDED]")
    
    def stream_response(self, prompt: str, stream_callback: Optional[Callable] = None):
        """
        Stream response from Ollama API
        
        Args:
            prompt: The prompt to send to Ollama
            stream_callback: Optional callback for each chunk
        """
        self.is_streaming = True
        
        # Clear output area for fresh response
        if self.output:
            self.output.configure(state='normal')
            self.output.delete(1.0, tk.END)
            self.output.configure(state='disabled')
        
        # Load system prompt from file
        system_prompt = ""
        try:
            with open("system-prompt.txt", "r", encoding="utf-8") as f:
                system_prompt = f.read().strip()
        except FileNotFoundError:
            print("Warning: system-prompt.txt not found, using empty system prompt")
        except Exception as e:
            print(f"Warning: Error reading system-prompt.txt: {e}")
        
        try:
            buffer = ""
            data = {
                "model": self.config['model'],
                "system": system_prompt,
                "prompt": prompt,
                "stream": True
            }
            
            with requests.post(self.config['url'], json=data, stream=True) as r:
                r.raise_for_status()
                
                for line in r.iter_lines():
                    if not line or not self.is_streaming:
                        break
                    
                    chunk = json.loads(line.decode())
                    
                    if 'response' in chunk:
                        buffer += chunk['response']
                        
                        # Batch updates for smoother display
                        if len(buffer) >= 3:
                            self.append_text(buffer)
                            if stream_callback:
                                stream_callback(buffer)
                            buffer = ""
                    
                    if chunk.get('done'):
                        if buffer:
                            self.append_text(buffer)
                            if stream_callback:
                                stream_callback(buffer)
                        break
            
            if self.is_streaming:  # Only show complete if not stopped
                if self.on_complete_callback:
                    self.on_complete_callback()
                
        except requests.exceptions.ConnectionError:
            self.append_text("\n\n[ERROR] Could not connect to Ollama. Make sure Ollama is running on localhost:11434")
        except Exception as e:
            if self.on_error_callback:
                self.on_error_callback(e)
        finally:
            self.is_streaming = False
    
    def stop_streaming(self):
        """Stop the streaming process"""
        self.is_streaming = False
    
    def append_text(self, text: str):
        """Append text with section detection and collapsing"""
        if not self.output:
            return
            
        # Skip section detection for clean text output
        # self._detect_and_process_content(text)
        
        # Regular text appending
        self.output.configure(state='normal')
        self.output.insert(tk.END, text)
        self.output.see(tk.END)
        self.output.configure(state='disabled')
    
    def show_status_message(self, message: str):
        """Show a large status message in the output area"""
        if not self.output:
            return
        
        self.output.configure(state='normal')
        
        # Clear current content and show status message
        self.output.delete(1.0, tk.END)
        
        # Add centered, large text
        self.output.insert(tk.END, f"\n\n{message}\n\n")
        
        # Style the status message
        self.output.tag_add("status_message", "1.0", tk.END)
        self.output.tag_config("status_message", 
                              font=(self.config['font_family'], 16, 'bold'),
                              foreground='#00ff00',  # Green color
                              justify='center')
        
        self.output.configure(state='disabled')
    
    
    
    
    def minimize_window(self):
        """Minimize the window"""
        self.root.iconify()
    
    def close_window(self):
        """Close the window"""
        self.is_streaming = False
        if self.root:
            self.root.destroy()
    
    def start_stream_async(self, prompt: str):
        """Start streaming in a separate thread"""
        self.stream_thread = threading.Thread(
            target=self.stream_response,
            args=(prompt,),
            daemon=True
        )
        self.stream_thread.start()
    
    def show(self, prompt: Optional[str] = None, auto_close: Optional[int] = None):
        """
        Show the popup window and optionally start streaming
        
        Args:
            prompt: Optional prompt to start streaming immediately
            auto_close: Optional auto-close time in milliseconds
        """
        self.create_window()
        
        if prompt:
            self.start_stream_async(prompt)
        
        if auto_close:
            self.root.after(auto_close, self.close_window)
        
        self.root.mainloop()
    
    def set_callbacks(self, on_complete: Optional[Callable] = None, 
                      on_error: Optional[Callable] = None):
        """Set completion and error callbacks"""
        self.on_complete_callback = on_complete
        self.on_error_callback = on_error


# Convenience function for quick usage
def show_popup(prompt: str, config: Optional[Dict] = None, auto_close: Optional[int] = None):
    """
    Quick function to show popup with a prompt
    
    Args:
        prompt: The prompt to send to Ollama
        config: Optional configuration dictionary
        auto_close: Optional auto-close time in milliseconds
    
    Example:
        show_popup("Tell me a joke")
        show_popup("Explain Python", {'window_width': 700})
    """
    popup = OllamaStreamPopup(config)
    popup.show(prompt, auto_close)


# Convenience function to show popup at cursor
def show_popup_at_cursor(prompt: str, config: Optional[Dict] = None):
    """
    Show popup at current cursor position
    
    Args:
        prompt: The prompt to send to Ollama
        config: Optional configuration dictionary
    
    Example:
        show_popup_at_cursor("Quick tip about Python")
    """
    cursor_config = {
        'follow_cursor': True,
        'blur_enabled': True,
        'rounded_corners': True,
        'corner_radius': 50
    }
    if config:
        cursor_config.update(config)
    
    popup = OllamaStreamPopup(cursor_config)
    popup.show(prompt)


# Example usage when run directly
if __name__ == "__main__":
    # Get prompt from command line or use default
    prompt = " ".join(sys.argv[1:]) or "Tell me a short story"
    
#     # Configuration optimized for blur effect
    blur_config = {
        'blur_enabled': True,
        'rounded_corners': True,
        'corner_radius': 50,
        'bg_color': "#303030",  # white works best with blur
        'fg_color': 'white',  # white text for contrast
        'window_width': 400,
        'window_height': 270,
        'transparency': 0.85,  # Slight transparency
        'follow_cursor': True
    }
    
    # Example: With callbacks
    popup = OllamaStreamPopup(blur_config)
    popup.set_callbacks(
        on_complete=lambda: print("✅ Streaming complete!"),
        on_error=lambda e: print(f"❌ Error: {e}")
    )
    popup.show(prompt)