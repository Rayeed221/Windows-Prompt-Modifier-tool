# text_enhancer.py
"""
Text Enhancement Tool with Auto Paste-back
Monitors for Ctrl+Shift hotkey, captures selected text, summarizes via AI, and replaces original text.
"""

import sys
import time
import threading
import keyboard
import pyperclip
import os
from popup import OllamaStreamPopup

class TextEnhancer:
    def __init__(self):
        self.is_processing = False
        self.original_text = ""
        self.enhanced_text = ""
        self.popup = None
        
        # Clear clipboard on initialization for clean start
        try:
            pyperclip.copy("")
        except:
            pass
        
        print("Text Enhancer initialized")
        print("Press Ctrl+Shift after selecting text to enhance")
    
    
    def reset_state(self):
        """Reset state for next usage"""
        self.original_text = ""
        self.enhanced_text = ""
        self.popup = None
        self.is_processing = False
        
        # Clear clipboard to ensure fresh state
        try:
            pyperclip.copy("")
        except:
            pass
            
        print("🔄 System reset - ready for next enhancement")
    
    def show_no_text_popup(self):
        """Show error popup when no text is selected"""
        def run_error_popup():
            try:
                # Create popup configuration for error message
                config = {
                    'window_width': 400,
                    'window_height': 150,
                    'blur_enabled': True,
                    'rounded_corners': True,
                    'corner_radius': 30,
                    'transparency': 0.9,
                    'follow_cursor': True
                }
                
                # Create popup instance
                popup = OllamaStreamPopup(config)
                popup.create_window()
                
                # Show error message
                popup.show_status_message("❌ No text selected!\n\nSelect text and try again.")
                
                # Auto-close after 2 seconds
                def close_popup():
                    time.sleep(2.0)
                    if popup and popup.root:
                        popup.close_window()
                
                # Run close in thread
                threading.Thread(target=close_popup, daemon=True).start()
                
                # Start the popup main loop (non-blocking for main thread)
                popup.root.mainloop()
                
            except Exception as e:
                print(f"Error showing no text popup: {e}")
            finally:
                # Always reset state
                self.reset_state()
        
        # Run entire popup in separate thread to avoid blocking
        threading.Thread(target=run_error_popup, daemon=True).start()
    
    def capture_selected_text(self):
        """Automatically copy selected text and return it"""
        try:
            # Clear clipboard first to ensure clean state
            pyperclip.copy("")
            time.sleep(0.1)
            
            # Store current clipboard content
            original_clipboard = ""
            try:
                original_clipboard = pyperclip.paste()
            except:
                pass
            
            # Small delay before sending Ctrl+C to allow hotkey to fully register
            time.sleep(0.2)
            
            # Send Ctrl+C to copy selected text
            keyboard.send('ctrl+c')
            time.sleep(0.1)  # Small delay for copy operation
            
            # Get new clipboard content
            try:
                new_clipboard = pyperclip.paste()
            except:
                return None
            
            # Check if text was actually copied (clipboard changed)
            if new_clipboard and new_clipboard != original_clipboard and new_clipboard.strip():
                return new_clipboard.strip()
            
            return None
            
        except Exception as e:
            print(f"Error capturing text: {e}")
            return None
    
    def on_text_complete(self):
        """Callback when AI processing is complete"""
        try:
            if self.popup and self.popup.output:
                # Get the enhanced text from popup
                self.enhanced_text = self.popup.output.get(1.0, 'end-1c').strip()
                
                if self.enhanced_text:
                    # Show status message in popup
                    self.popup.show_status_message("Generation copied and pasting...")
                    
                    # Small delay then paste back
                    time.sleep(0.5)
                    self.paste_back_text()
                    
                    # Wait 3 seconds then close popup
                    time.sleep(3.0)
                    self.popup.close_window()
                else:
                    print("⚠️ No enhanced text found to paste back")
                    if self.popup:
                        self.popup.show_status_message("⚠️ No text generated")
        except Exception as e:
            print(f"Error in completion callback: {e}")
        finally:
            # Always reset state and processing flag
            self.reset_state()
            self.is_processing = False
    
    def on_text_error(self, error):
        """Callback when AI processing encounters error"""
        print(f"AI processing error: {error}")
        try:
            if self.popup:
                self.popup.close_window()
        except Exception as e:
            print(f"Error closing popup: {e}")
        finally:
            # Always reset state
            self.reset_state()
            self.is_processing = False
    
    def paste_back_text(self):
        """Paste the enhanced text back to replace original selection"""
        try:
            if self.enhanced_text:
                print(f"📋 Copying to clipboard: {self.enhanced_text[:50]}{'...' if len(self.enhanced_text) > 50 else ''}")
                
                # Copy enhanced text to clipboard
                pyperclip.copy(self.enhanced_text)
                time.sleep(0.2)  # Increased delay for clipboard
                
                # Verify clipboard content
                clipboard_content = pyperclip.paste()
                print(f"📋 Clipboard contains: {clipboard_content[:50]}{'...' if len(clipboard_content) > 50 else ''}")
                
                # Send Ctrl+V to paste back (this will replace the originally selected text)
                print("📝 Sending Ctrl+V...")
                keyboard.send('ctrl+v')
                time.sleep(0.1)
                
                print(f"✅ Text enhanced and pasted back successfully")
            
        except Exception as e:
            print(f"❌ Error pasting back text: {e}")
            import traceback
            traceback.print_exc()
    
    def process_selected_text(self):
        """Main processing function"""
        if self.is_processing:
            print("Already processing...")
            return
        
        print("🔍 Capturing selected text...")
        
        # Clear clipboard first to ensure fresh start
        try:
            pyperclip.copy("")
            time.sleep(0.05)
        except:
            pass
        
        # Set processing flag first
        self.is_processing = True
        
        # Capture selected text
        selected_text = self.capture_selected_text()
        
        if not selected_text:
            print("❌ No text selected or failed to capture")
            # Reset immediately for no-text case, popup will handle its own reset
            self.is_processing = False
            self.show_no_text_popup()
            return
        
        print(f"📝 Captured text: {selected_text[:50]}{'...' if len(selected_text) > 50 else ''}")
        
        self.original_text = selected_text
        
        # Set a timeout to reset processing state after 60 seconds
        def timeout_reset():
            time.sleep(60)
            if self.is_processing:
                print("⏰ Processing timeout - resetting state")
                self.reset_state()
        
        threading.Thread(target=timeout_reset, daemon=True).start()
        
        # Create popup configuration
        config = {
            'window_width': 500,
            'window_height': 300,
            'blur_enabled': True,
            'rounded_corners': True,
            'corner_radius': 50,
            'transparency': 0.9,
            'follow_cursor': True
        }
        
        # Create popup instance
        self.popup = OllamaStreamPopup(config)
        
        # Set callbacks - run completion callback in thread to avoid blocking UI
        def threaded_completion():
            threading.Thread(target=self.on_text_complete, daemon=True).start()
        
        self.popup.set_callbacks(
            on_complete=threaded_completion,
            on_error=self.on_text_error
        )
        
        # Pass only the user text - popup.py will handle system prompt
        user_prompt = selected_text
        
        # Start processing - this will block until completion + 3 seconds
        def run_popup():
            try:
                self.popup.show(user_prompt)
            except Exception as e:
                print(f"Popup error: {e}")
            finally:
                # Ensure processing flag is reset if popup fails
                self.is_processing = False
        
        popup_thread = threading.Thread(target=run_popup, daemon=True)
        popup_thread.start()
    
    def on_hotkey(self):
        """Hotkey callback function"""
        print("🔥 Hotkey pressed: Ctrl+Shift")
        
        # Run in separate thread to avoid blocking hotkey detection
        process_thread = threading.Thread(target=self.process_selected_text, daemon=True)
        process_thread.start()
    
    def start_monitoring(self):
        """Start monitoring for hotkey"""
        try:
            print("🎯 Monitoring for Ctrl+Shift...")
            keyboard.add_hotkey('ctrl+shift', self.on_hotkey)
            
            # Keep the script running
            print("✅ Text Enhancer is running!")
            print("Select text and press Ctrl+Shift to enhance")
            print("Press Ctrl+Shift+Esc to exit")
            
            keyboard.wait('ctrl+shift+esc')
            
        except KeyboardInterrupt:
            print("\n👋 Exiting Text Enhancer...")
        except Exception as e:
            print(f"❌ Error: {e}")

def main():
    """Main function"""
    enhancer = TextEnhancer()
    enhancer.start_monitoring()

if __name__ == "__main__":
    main()