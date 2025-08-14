#!/usr/bin/env python3
"""
RK3562 Unified UDP Server - Fixed for current device mapping
"""

import evdev
from evdev import InputDevice, categorize, ecodes
import socket
import struct
import time
import threading
import select

class UnifiedUDPServer:
    def __init__(self, target_ip, udp_port=8889):
        self.target_ip = target_ip
        self.udp_port = udp_port
        
        # Single UDP socket for everything
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.target = (target_ip, udp_port)
        
        # Updated device mappings based on current system
        try:
            self.keyboard_device = evdev.InputDevice('/dev/input/event6')
            print(f"✅ Keyboard: {self.keyboard_device.name} at /dev/input/event6")
        except:
            self.keyboard_device = None
            print("❌ Keyboard not found at /dev/input/event6")
            
        try:
            self.mouse_device = evdev.InputDevice('/dev/input/event12')
            print(f"✅ Mouse: {self.mouse_device.name} at /dev/input/event12")
        except:
            self.mouse_device = None
            print("❌ Mouse not found at /dev/input/event12")
        
        # Statistics
        self.stats = {
            'mouse_moves': 0,
            'mouse_clicks': 0,
            'key_presses': 0,
            'packets_sent': 0,
            'errors': 0
        }
        
        self.running = True
        
    def send_mouse_event(self, event_type, x=0, y=0, button=0):
        """Send mouse event via UDP"""
        try:
            if event_type == 'move':
                packet = struct.pack('!Bhh', 0x01, x, y)
                self.sock.sendto(packet, self.target)
                self.stats['mouse_moves'] += 1
                self.stats['packets_sent'] += 1
                
            elif event_type == 'button_down':
                packet = struct.pack('!BB', 0x02, button)
                self.sock.sendto(packet, self.target)
                self.stats['mouse_clicks'] += 1
                self.stats['packets_sent'] += 1
                print(f"🖱️  Button {button} DOWN")
                
            elif event_type == 'button_up':
                packet = struct.pack('!BB', 0x03, button)
                self.sock.sendto(packet, self.target)
                self.stats['packets_sent'] += 1
                print(f"🖱️  Button {button} UP")
                
            return True
        except Exception as e:
            print(f"❌ Mouse send error: {e}")
            self.stats['errors'] += 1
            return False
    
    def send_keyboard_event(self, key_code, state):
        """Send keyboard event via UDP"""
        try:
            # Only send press and release events (not hold/repeat)
            if state not in [0, 1]:
                return True
                
            key_name = ecodes.KEY.get(key_code, f"KEY_{key_code}")
            action = "press" if state == 1 else "release"
            
            message = f"KEY:{key_name}:{action}"
            self.sock.sendto(message.encode('utf-8'), self.target)
            
            if state == 1:  # Count only key presses
                self.stats['key_presses'] += 1
                print(f"⌨️  Sent: {key_name} (press)")
            
            self.stats['packets_sent'] += 1
            return True
            
        except Exception as e:
            print(f"❌ Keyboard send error: {e}")
            self.stats['errors'] += 1
            return False
    
    def handle_mouse(self):
        """Handle mouse events"""
        if not self.mouse_device:
            return
            
        print(f"🖱️  Mouse handler started")
        
        try:
            for event in self.mouse_device.read_loop():
                if not self.running:
                    break
                    
                # Handle relative movement
                if event.type == ecodes.EV_REL:
                    if event.code == ecodes.REL_X:
                        self.send_mouse_event('move', x=event.value, y=0)
                    elif event.code == ecodes.REL_Y:
                        self.send_mouse_event('move', x=0, y=event.value)
                
                # Handle button events
                elif event.type == ecodes.EV_KEY:
                    button_map = {
                        ecodes.BTN_LEFT: 1,
                        ecodes.BTN_RIGHT: 2,
                        ecodes.BTN_MIDDLE: 4,
                        272: 1,  # Alternative LEFT
                        273: 2,  # Alternative RIGHT
                        274: 4   # Alternative MIDDLE
                    }
                    
                    if event.code in button_map:
                        button = button_map[event.code]
                        if event.value == 1:  # Pressed
                            self.send_mouse_event('button_down', button=button)
                        elif event.value == 0:  # Released
                            self.send_mouse_event('button_up', button=button)
                            
        except Exception as e:
            print(f"❌ Mouse handler error: {e}")
    
    def handle_keyboard(self):
        """Handle keyboard events"""
        if not self.keyboard_device:
            return
            
        print(f"⌨️  Keyboard handler started")
        
        try:
            for event in self.keyboard_device.read_loop():
                if not self.running:
                    break
                    
                # Handle key events
                if event.type == ecodes.EV_KEY:
                    # Only process press (1) and release (0), ignore repeat (2)
                    if event.value in [0, 1]:
                        self.send_keyboard_event(event.code, event.value)
                    
        except Exception as e:
            print(f"❌ Keyboard handler error: {e}")
    
    def show_stats(self):
        """Show statistics periodically"""
        last_stats = self.stats.copy()
        
        while self.running:
            time.sleep(1)
            
            # Calculate rates
            move_rate = self.stats['mouse_moves'] - last_stats['mouse_moves']
            click_rate = self.stats['mouse_clicks'] - last_stats['mouse_clicks']
            key_rate = self.stats['key_presses'] - last_stats['key_presses']
            packet_rate = self.stats['packets_sent'] - last_stats['packets_sent']
            
            print(f"\r📊 Stats: Moves:{move_rate}/s Clicks:{click_rate}/s Keys:{key_rate}/s " +
                  f"Packets:{packet_rate}/s Errors:{self.stats['errors']}", end="", flush=True)
            
            last_stats = self.stats.copy()
    
    def run(self):
        """Run the server"""
        print("\n" + "="*60)
        print("🚀 RK3562 Unified UDP Server (Fixed)")
        print("="*60)
        print(f"Target: {self.target_ip}:{self.udp_port}")
        print(f"Protocol: UDP only")
        print(f"Keyboard: /dev/input/event6")
        print(f"Mouse: /dev/input/event12")
        print("="*60)
        
        # Start handler threads
        threads = []
        
        if self.mouse_device:
            mouse_thread = threading.Thread(target=self.handle_mouse)
            mouse_thread.daemon = True
            mouse_thread.start()
            threads.append(mouse_thread)
        
        if self.keyboard_device:
            keyboard_thread = threading.Thread(target=self.handle_keyboard)
            keyboard_thread.daemon = True
            keyboard_thread.start()
            threads.append(keyboard_thread)
        
        # Start stats thread
        stats_thread = threading.Thread(target=self.show_stats)
        stats_thread.daemon = True
        stats_thread.start()
        threads.append(stats_thread)
        
        print("\n✅ Server running. Press Ctrl+C to stop.\n")
        
        try:
            while self.running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n\n🛑 Stopping server...")
            self.running = False
            
            print(f"\n📊 Final Stats:")
            print(f"  Mouse Moves: {self.stats['mouse_moves']}")
            print(f"  Mouse Clicks: {self.stats['mouse_clicks']}")
            print(f"  Key Presses: {self.stats['key_presses']}")
            print(f"  Total Packets: {self.stats['packets_sent']}")
            print(f"  Errors: {self.stats['errors']}")
            print("✅ Server stopped")

def main():
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python3 rk3562_udp_server.py <target_ip> [udp_port]")
        print("Example: python3 rk3562_udp_server.py 192.168.0.152")
        sys.exit(1)
    
    target_ip = sys.argv[1]
    udp_port = int(sys.argv[2]) if len(sys.argv) > 2 else 8889
    
    server = UnifiedUDPServer(target_ip, udp_port)
    server.run()

if __name__ == "__main__":
    main()
