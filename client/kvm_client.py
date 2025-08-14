#!/usr/bin/env python3
"""
Final Optimized UDP KVM Client for macOS
- Single UDP port for both mouse and keyboard
- Only executes keyboard on PRESS events (not release)
- Optimized for low latency with native CoreGraphics
"""

import socket
import struct
import time
import threading
import platform

# macOS native API for best performance
if platform.system() == 'Darwin':
    try:
        from Quartz import (
            CGEventCreateMouseEvent, CGEventPost,
            CGEventCreateKeyboardEvent, CGEventCreateScrollWheelEvent,
            kCGEventMouseMoved, kCGEventLeftMouseDown, kCGEventLeftMouseUp,
            kCGEventRightMouseDown, kCGEventRightMouseUp,
            kCGEventOtherMouseDown, kCGEventOtherMouseUp,
            kCGEventScrollWheel, kCGHIDEventTap,
            kCGMouseButtonLeft, kCGMouseButtonRight, kCGMouseButtonCenter,
            CGEventGetLocation, CGEventCreate
        )
        USE_NATIVE = True
        print("✅ Using native macOS CoreGraphics for best performance")
    except ImportError:
        print("⚠️  CoreGraphics not available, falling back to pyautogui")
        USE_NATIVE = False
        import pyautogui
        pyautogui.PAUSE = 0
        pyautogui.FAILSAFE = False
else:
    USE_NATIVE = False
    import pyautogui
    pyautogui.PAUSE = 0
    pyautogui.FAILSAFE = False

class FinalUDPKVMClient:
    def __init__(self, server_ip='192.168.1.248', port=8889):
        """
        Initialize optimized KVM client
        """
        self.server_ip = server_ip
        self.port = port
        
        # Single UDP socket for all events
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 256*1024)
        self.sock.bind(('', port))
        self.sock.setblocking(False)
        
        # Mouse state
        self.mouse_x = 0
        self.mouse_y = 0
        self.mouse_sensitivity = 2.5
        self.get_current_position()
        
        # Event batching for smooth mouse movement
        self.accumulated_x = 0
        self.accumulated_y = 0
        self.last_mouse_update = time.perf_counter()
        
        # Key mapping for macOS
        self.key_map = {
            # Letters
            'KEY_A': 0, 'KEY_B': 11, 'KEY_C': 8, 'KEY_D': 2,
            'KEY_E': 14, 'KEY_F': 3, 'KEY_G': 5, 'KEY_H': 4,
            'KEY_I': 34, 'KEY_J': 38, 'KEY_K': 40, 'KEY_L': 37,
            'KEY_M': 46, 'KEY_N': 45, 'KEY_O': 31, 'KEY_P': 35,
            'KEY_Q': 12, 'KEY_R': 15, 'KEY_S': 1, 'KEY_T': 17,
            'KEY_U': 32, 'KEY_V': 9, 'KEY_W': 13, 'KEY_X': 7,
            'KEY_Y': 16, 'KEY_Z': 6,
            
            # Numbers
            'KEY_1': 18, 'KEY_2': 19, 'KEY_3': 20, 'KEY_4': 21,
            'KEY_5': 23, 'KEY_6': 22, 'KEY_7': 26, 'KEY_8': 28,
            'KEY_9': 25, 'KEY_0': 29,
            
            # Special keys
            'KEY_SPACE': 49, 'KEY_ENTER': 36, 'KEY_TAB': 48,
            'KEY_BACKSPACE': 51, 'KEY_DELETE': 117, 'KEY_ESC': 53,
            'KEY_LEFTSHIFT': 56, 'KEY_RIGHTSHIFT': 60,
            'KEY_LEFTCTRL': 59, 'KEY_RIGHTCTRL': 62,
            'KEY_LEFTALT': 58, 'KEY_RIGHTALT': 61,
            'KEY_LEFTMETA': 55, 'KEY_RIGHTMETA': 54,
            
            # Arrow keys
            'KEY_UP': 126, 'KEY_DOWN': 125, 'KEY_LEFT': 123, 'KEY_RIGHT': 124,
            
            # Punctuation
            'KEY_COMMA': 43, 'KEY_DOT': 47, 'KEY_SLASH': 44,
            'KEY_SEMICOLON': 41, 'KEY_APOSTROPHE': 39,
            'KEY_LEFTBRACE': 33, 'KEY_RIGHTBRACE': 30,
            'KEY_BACKSLASH': 42, 'KEY_MINUS': 27, 'KEY_EQUAL': 24,
            'KEY_GRAVE': 50,
        }
        
        # Track processed packets to avoid duplicates
        self.last_key_event = None
        self.last_key_time = 0
        
        # Statistics
        self.stats = {
            'mouse_events': 0,
            'clicks': 0,
            'key_presses': 0,
            'key_releases': 0,
            'latency_ms': 0,
            'packets_received': 0,
            'duplicates_filtered': 0
        }
        
        self.running = True
    
    def get_current_position(self):
        """Get current mouse position"""
        if USE_NATIVE:
            event = CGEventCreate(None)
            point = CGEventGetLocation(event)
            self.mouse_x = point.x
            self.mouse_y = point.y
        else:
            pos = pyautogui.position()
            self.mouse_x = pos[0]
            self.mouse_y = pos[1]
    
    def move_mouse_native(self, dx, dy):
        """Move mouse using native macOS API"""
        # Apply sensitivity
        dx = int(dx * self.mouse_sensitivity)
        dy = int(dy * self.mouse_sensitivity)
        
        # Update position
        self.mouse_x += dx
        self.mouse_y += dy
        
        # Boundary checking
        self.mouse_x = max(0, min(3840, self.mouse_x))
        self.mouse_y = max(0, min(2160, self.mouse_y))
        
        # Create and post event
        event = CGEventCreateMouseEvent(
            None,
            kCGEventMouseMoved,
            (self.mouse_x, self.mouse_y),
            kCGMouseButtonLeft
        )
        CGEventPost(kCGHIDEventTap, event)
    
    def click_mouse_native(self, button, is_press):
        """Handle mouse button events"""
        button_map = {
            1: (kCGEventLeftMouseDown, kCGEventLeftMouseUp, kCGMouseButtonLeft),
            2: (kCGEventRightMouseDown, kCGEventRightMouseUp, kCGMouseButtonRight),
            3: (kCGEventOtherMouseDown, kCGEventOtherMouseUp, kCGMouseButtonCenter),
        }
        
        if button in button_map:
            down_event, up_event, button_type = button_map[button]
            event_type = down_event if is_press else up_event
            
            event = CGEventCreateMouseEvent(
                None,
                event_type,
                (self.mouse_x, self.mouse_y),
                button_type
            )
            CGEventPost(kCGHIDEventTap, event)
            self.stats['clicks'] += 1
    
    def handle_keyboard_event(self, key_name, is_press):
        """Handle keyboard events - ONLY type on press, not release"""
        # Filter duplicates (same event within 50ms)
        current_time = time.time()
        current_event = (key_name, is_press)
        
        if current_event == self.last_key_event and (current_time - self.last_key_time) < 0.05:
            self.stats['duplicates_filtered'] += 1
            return
        
        self.last_key_event = current_event
        self.last_key_time = current_time
        
        if is_press:
            # Only type character on PRESS event
            self.stats['key_presses'] += 1
            
            if USE_NATIVE and key_name in self.key_map:
                keycode = self.key_map[key_name]
                # For regular keys, create and post a key press event
                if not key_name.startswith('KEY_LEFT') and not key_name.startswith('KEY_RIGHT'):
                    # Regular key - type it
                    event = CGEventCreateKeyboardEvent(None, keycode, True)
                    CGEventPost(kCGHIDEventTap, event)
                    # Immediately release for typing
                    event = CGEventCreateKeyboardEvent(None, keycode, False)
                    CGEventPost(kCGHIDEventTap, event)
                    print(f"⌨️  {key_name} -> Typed")
                else:
                    # Modifier key - hold down
                    event = CGEventCreateKeyboardEvent(None, keycode, True)
                    CGEventPost(kCGHIDEventTap, event)
                    print(f"⌨️  {key_name} -> Pressed (modifier)")
            elif not USE_NATIVE:
                # PyAutoGUI fallback
                key = key_name.replace('KEY_', '').lower()
                if key in ['leftshift', 'rightshift', 'leftctrl', 'rightctrl', 'leftalt', 'rightalt']:
                    pyautogui.keyDown(key)
                else:
                    pyautogui.press(key)
                print(f"⌨️  {key_name} -> Typed (pyautogui)")
        else:
            # Release event - only handle for modifier keys
            self.stats['key_releases'] += 1
            
            if key_name.startswith('KEY_LEFT') or key_name.startswith('KEY_RIGHT'):
                if USE_NATIVE and key_name in self.key_map:
                    keycode = self.key_map[key_name]
                    event = CGEventCreateKeyboardEvent(None, keycode, False)
                    CGEventPost(kCGHIDEventTap, event)
                    print(f"⌨️  {key_name} -> Released (modifier)")
                elif not USE_NATIVE:
                    key = key_name.replace('KEY_', '').lower()
                    pyautogui.keyUp(key)
    
    def handle_events(self):
        """Handle all events from single UDP socket"""
        print(f"🚀 Handler started (UDP port {self.port})")
        
        while self.running:
            try:
                # Batch read all available packets
                packets = []
                deadline = time.perf_counter() + 0.008  # 8ms window (125Hz)
                
                while time.perf_counter() < deadline:
                    try:
                        data, addr = self.sock.recvfrom(1024)
                        packets.append(data)
                        self.stats['packets_received'] += 1
                    except BlockingIOError:
                        break
                    except socket.error:
                        break
                
                # Process all packets
                for data in packets:
                    if len(data) < 2:
                        continue
                    
                    msg_type = data[0]
                    
                    # Mouse events (0x01-0x04)
                    if msg_type == 0x01 and len(data) >= 5:  # Mouse move
                        x = struct.unpack('!h', data[1:3])[0]
                        y = struct.unpack('!h', data[3:5])[0]
                        self.accumulated_x += x
                        self.accumulated_y += y
                        self.stats['mouse_events'] += 1
                        
                    elif msg_type == 0x02 and len(data) >= 2:  # Button down
                        button = data[1]
                        if USE_NATIVE:
                            self.click_mouse_native(button, True)
                        else:
                            if button == 1:
                                pyautogui.mouseDown()
                            elif button == 2:
                                pyautogui.mouseDown(button='right')
                            elif button == 3:
                                pyautogui.mouseDown(button='middle')
                    
                    elif msg_type == 0x03 and len(data) >= 2:  # Button up
                        button = data[1]
                        if USE_NATIVE:
                            self.click_mouse_native(button, False)
                        else:
                            if button == 1:
                                pyautogui.mouseUp()
                            elif button == 2:
                                pyautogui.mouseUp(button='right')
                            elif button == 3:
                                pyautogui.mouseUp(button='middle')
                    
                    elif msg_type == 0x04 and len(data) >= 2:  # Scroll
                        delta = struct.unpack('!b', data[1:2])[0]
                        if USE_NATIVE:
                            event = CGEventCreateScrollWheelEvent(None, 0, 1, delta * 3)
                            CGEventPost(kCGHIDEventTap, event)
                        else:
                            pyautogui.scroll(delta * 3)
                    
                    # Check for text-based keyboard format
                    else:
                        try:
                            # Try to decode as text
                            text = data.decode('utf-8', errors='ignore').strip()
                            if text.startswith('KEY:'):
                                parts = text.split(':')
                                if len(parts) == 3:
                                    key_name = parts[1]
                                    is_press = (parts[2] == 'press')
                                    self.handle_keyboard_event(key_name, is_press)
                        except:
                            pass
                
                # Apply accumulated mouse movement
                current_time = time.perf_counter()
                if (self.accumulated_x != 0 or self.accumulated_y != 0):
                    if USE_NATIVE:
                        self.move_mouse_native(self.accumulated_x, self.accumulated_y)
                    else:
                        pyautogui.moveRel(
                            self.accumulated_x * self.mouse_sensitivity,
                            self.accumulated_y * self.mouse_sensitivity,
                            duration=0
                        )
                    
                    # Calculate latency
                    latency = (current_time - self.last_mouse_update) * 1000
                    self.stats['latency_ms'] = latency
                    
                    # Reset
                    self.accumulated_x = 0
                    self.accumulated_y = 0
                    self.last_mouse_update = current_time
                
                # Small sleep to prevent CPU spinning
                if not packets:
                    time.sleep(0.001)
                    
            except Exception as e:
                print(f"❌ Handler error: {e}")
                time.sleep(0.01)
    
    def print_stats(self):
        """Print statistics periodically"""
        last_stats = self.stats.copy()
        
        while self.running:
            time.sleep(5)
            
            # Calculate rates
            mouse_rate = self.stats['mouse_events'] - last_stats['mouse_events']
            click_rate = self.stats['clicks'] - last_stats['clicks']
            key_press_rate = self.stats['key_presses'] - last_stats['key_presses']
            key_release_rate = self.stats['key_releases'] - last_stats['key_releases']
            packet_rate = self.stats['packets_received'] - last_stats['packets_received']
            dup_rate = self.stats['duplicates_filtered'] - last_stats['duplicates_filtered']
            
            print(f"\n📊 Mouse:{mouse_rate}/5s Clicks:{click_rate}/5s KeyPress:{key_press_rate}/5s KeyRel:{key_release_rate}/5s Packets:{packet_rate}/5s DupsFiltered:{dup_rate} Latency:{self.stats['latency_ms']:.1f}ms")
            
            last_stats = self.stats.copy()
    
    def run(self):
        """Main run method"""
        print("\n" + "="*60)
        print("🚀 Final Optimized UDP KVM Client")
        print("="*60)
        print(f"Server: {self.server_ip}")
        print(f"UDP Port: {self.port} (unified for mouse & keyboard)")
        print(f"Native API: {'Yes' if USE_NATIVE else 'No (pyautogui)'}")
        print("Keyboard: Types on PRESS only (not release)")
        print("="*60)
        
        # Start handler thread
        handler_thread = threading.Thread(target=self.handle_events, daemon=True)
        handler_thread.start()
        
        stats_thread = threading.Thread(target=self.print_stats, daemon=True)
        stats_thread.start()
        
        print("\n✅ Client running. Press Ctrl+C to stop.")
        print("📝 Keyboard will type characters only on key press")
        print("🖱️  Mouse movement, clicks, and scroll are fully supported")
        print()
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down...")
            self.running = False
            time.sleep(0.5)

def main():
    import sys
    
    # Get server IP from command line or use default
    if len(sys.argv) > 1:
        server_ip = sys.argv[1]
    else:
        server_ip = "192.168.1.248"  # Default RK3562 IP
    
    print(f"Connecting to RK3562 server at {server_ip}")
    client = FinalUDPKVMClient(server_ip)
    
    try:
        client.run()
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()