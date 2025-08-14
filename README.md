# RK3562 Reverse KVM over Network

A high-performance KVM (Keyboard, Video, Mouse) solution that allows you to control a Mac/PC from an RK3562 development board's keyboard and mouse over the network using UDP protocol.

## Features

- **Ultra-low latency**: <10ms using UDP protocol
- **Full keyboard support**: All keys including modifiers
- **Complete mouse control**: Movement, clicks, and scroll
- **Native macOS integration**: Uses CoreGraphics for optimal performance
- **Real-time statistics**: Monitor performance and packet transmission
- **Zero configuration**: Simple setup with minimal dependencies

## Architecture

```
RK3562 Board                    Network                    Mac/PC
[USB Keyboard] ──┐                                    ┌──> [Virtual Keyboard]
                 ├─> [Server] ──── UDP:8889 ────> [Client]
[USB Mouse] ─────┘                                    └──> [Virtual Mouse]
```

## Requirements

### RK3562 Board
- Debian/Ubuntu-based Linux
- Python 3.x
- python3-evdev package
- USB keyboard and mouse connected

### Mac/PC Client
- macOS (tested) or Linux/Windows (with pyautogui)
- Python 3.x
- Quartz (CoreGraphics) for macOS
- pyautogui as fallback

## Installation

### Server Setup (RK3562)

1. **Install dependencies:**
```bash
ssh root@<RK3562_IP>
apt-get update
apt-get install -y python3 python3-evdev
```

2. **Deploy server:**
```bash
mkdir -p /opt/reverse_kvm
scp server/kvm_server.py root@<RK3562_IP>:/opt/reverse_kvm/
```

3. **Verify input devices:**
```bash
ls -la /dev/input/event*
# Keyboard should be at /dev/input/event6
# Mouse should be at /dev/input/event12
```

If devices are different, update the paths in `kvm_server.py`:
```python
self.keyboard_device = evdev.InputDevice('/dev/input/eventX')
self.mouse_device = evdev.InputDevice('/dev/input/eventY')
```

### Client Setup (Mac)

1. **Install Python dependencies:**
```bash
# For macOS (recommended - uses native APIs)
pip3 install pyobjc-framework-Quartz

# Optional fallback
pip3 install pyautogui
```

2. **Copy client script:**
```bash
cp client/kvm_client.py ~/Desktop/
```

## Usage

### Start Server (RK3562)
```bash
ssh root@<RK3562_IP>
cd /opt/reverse_kvm
python3 kvm_server.py <CLIENT_IP>

# Example:
python3 kvm_server.py 192.168.0.152
```

### Start Client (Mac)
```bash
python3 kvm_client.py <SERVER_IP>

# Example:
python3 kvm_client.py 192.168.0.113
```

## Configuration

### Default Settings
- **UDP Port**: 8889
- **Protocol**: UDP (for low latency)
- **Packet Format**:
  - Mouse: Binary (5 bytes for movement, 2 bytes for buttons)
  - Keyboard: Text (`KEY:KEY_NAME:action`)

### Finding Correct Input Devices

To identify the correct input devices on RK3562:

```bash
# List all input devices
for i in $(seq 0 14); do 
  echo -n "event$i: "
  cat /sys/class/input/event$i/device/name 2>/dev/null
done

# Find devices with keyboard capabilities
python3 -c "
import evdev
for i in range(15):
    try:
        dev = evdev.InputDevice(f'/dev/input/event{i}')
        caps = dev.capabilities()
        if 1 in caps and len(caps[1]) > 100:
            print(f'Keyboard: event{i} - {dev.name}')
    except: pass
"

# Find devices with mouse movement (REL events)
python3 -c "
import evdev
for i in range(15):
    try:
        dev = evdev.InputDevice(f'/dev/input/event{i}')
        caps = dev.capabilities()
        if 2 in caps and 0 in caps[2] and 1 in caps[2]:
            print(f'Mouse: event{i} - {dev.name} - REL: {caps[2]}')
    except: pass
"
```

## Performance

- **Latency**: <10ms typical
- **Mouse Movement**: Smooth and responsive
- **Keyboard**: Instant response
- **Network**: UDP protocol minimizes overhead

### Statistics Display

Both server and client show real-time statistics:
```
📊 Stats: Moves:125/s Clicks:2/s Keys:15/s Packets:142/s Errors:0
```

## Troubleshooting

### No Mouse Movement
- Check if mouse device has REL (relative) events
- Common issue: Using wrong event device that lacks REL[0,1]
- Solution: Find device with REL capabilities using the script above

### No Keyboard Input
- Verify keyboard device has KEY capabilities
- Check for multiple keyboard devices (use the one with most keys)

### High Latency
- Ensure using UDP protocol (not TCP)
- Check network connectivity
- Verify no firewall blocking UDP port 8889

### Multiple Characters on Keypress
- Check only one server instance is running
- Kill any duplicate processes: `pkill -f kvm_server`

### Permission Issues
- Server must run as root or have input device permissions
- Add user to `input` group: `usermod -a -G input username`

## Network Requirements

- Both devices on same network (or routable networks)
- UDP port 8889 open
- Low latency network preferred (<50ms ping)

## Security Considerations

- Server accepts packets from specified IP only
- No authentication (designed for trusted local networks)
- For production use, consider adding:
  - Encryption (AES)
  - Authentication tokens
  - Rate limiting

## License

MIT License - See LICENSE file for details

## Contributing

Pull requests welcome! Please test thoroughly before submitting.

## Credits

Developed for RK3562 development board with focus on minimal latency and maximum compatibility.