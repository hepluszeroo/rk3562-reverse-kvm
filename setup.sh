#!/bin/bash

# Setup script for RK3562 Reverse KVM

echo "RK3562 Reverse KVM Setup"
echo "========================"

# Check if running on RK3562 or client
read -p "Are you setting up the (S)erver or (C)lient? [S/C]: " choice

case "$choice" in
  s|S)
    echo "Setting up Server (RK3562)..."
    
    # Update system
    echo "Updating system packages..."
    apt-get update
    
    # Install dependencies
    echo "Installing Python and evdev..."
    apt-get install -y python3 python3-pip
    
    # Try to install evdev
    apt-get install -y python3-evdev || pip3 install evdev
    
    # Create directory
    mkdir -p /opt/reverse_kvm
    
    # Copy server file
    cp server/kvm_server.py /opt/reverse_kvm/
    
    # Find input devices
    echo ""
    echo "Detecting input devices..."
    echo "=========================="
    for i in $(seq 0 14); do 
      if [ -e "/dev/input/event$i" ]; then
        echo -n "event$i: "
        cat /sys/class/input/event$i/device/name 2>/dev/null || echo "Unknown"
      fi
    done
    
    echo ""
    echo "Server setup complete!"
    echo "Start with: python3 /opt/reverse_kvm/kvm_server.py <CLIENT_IP>"
    ;;
    
  c|C)
    echo "Setting up Client..."
    
    # Detect OS
    if [[ "$OSTYPE" == "darwin"* ]]; then
      echo "Detected macOS"
      echo "Installing Quartz framework..."
      pip3 install pyobjc-framework-Quartz
    fi
    
    echo "Installing pyautogui as fallback..."
    pip3 install pyautogui
    
    echo ""
    echo "Client setup complete!"
    echo "Start with: python3 client/kvm_client.py <SERVER_IP>"
    ;;
    
  *)
    echo "Invalid choice. Please run again and select S or C."
    exit 1
    ;;
esac