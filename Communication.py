# Communication.py
import threading
import time
import socket

class RobotCommunicator:
    def __init__(self, shared_data, robot_ip='192.168.100.127', robot_port=8080):
        self.shared_data = shared_data
        self.running = True
        
        # Socket connection parameters
        self.robot_ip = robot_ip
        self.robot_port = robot_port
        self.socket = None
        self.connected = False
        
        # Internal state to prevent multiple actions for the same gesture
        self._last_processed_gesture_id = 0
        self._waiting_for_completion = False

    def connect_to_robot(self):
        """Establish connection to RobotStudio"""
        try:
            print(f"Connecting to RobotStudio at {self.robot_ip}:{self.robot_port}...")
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10.0)
            self.socket.connect((self.robot_ip, self.robot_port))
            self.socket.settimeout(30.0)  # Set default timeout for operations
            self.connected = True
            print("Successfully connected to RobotStudio!")
            return True
        except Exception as e:
            print(f"Failed to connect to RobotStudio: {e}")
            self.connected = False
            return False

    def send_command(self, command):
        """Send command to RobotStudio"""
        if not self.connected or self.socket is None:
            print("Not connected to RobotStudio. Cannot send command.")
            return False
        
        try:
            # Make sure command ends with newline
            if not command.endswith('\n'):
                command += '\n'
                
            self.socket.send(command.encode('utf-8'))
            print(f"Sent command to RobotStudio: {command.strip()}")
            return True
        except Exception as e:
            print(f"Failed to send command to RobotStudio: {e}")
            self.connected = False
            return False

    def wait_for_completion(self):
        """Wait for completion signal from RobotStudio"""
        if not self.connected or self.socket is None:
            print("Not connected to RobotStudio. Cannot wait for completion.")
            return False
        
        try:
            print("Waiting for completion signal from RobotStudio...")
            data = self.socket.recv(1024).decode('utf-8').strip()
            print(f"Raw response from RobotStudio: '{data}'")
            
            if "CURRENT_PROCESS_DONE" in data.upper():
                print("✅ Received completion signal from RobotStudio.")
                return True
            elif "ERROR" in data.upper():
                print(f"❌ RobotStudio reported error: {data}")
                return False
            else:
                print(f"⚠️ Received unexpected response from RobotStudio: '{data}'")
                return False
                
        except socket.timeout:
            print("❌ Timeout waiting for completion signal from RobotStudio.")
            return False
        except Exception as e:
            print(f"❌ Error while waiting for completion signal: {e}")
            self.connected = False
            return False

    def _execute_robot_action(self, gesture_id, vision_data):
        print(f"\n--- ROBOT ACTION TRIGGERED: ID {gesture_id} ---")
        
        if not self.connected:
            print("❌ Not connected to RobotStudio. Cannot execute action.")
            return
            
        if gesture_id == 1:
            # ID 1: Index Only - PICK operation
            if not vision_data:
                print("⚠️ Warning: No parts detected by Vision for PICK operation.")
                return
            
            # Get the first part detected as target
            target_part_id = list(vision_data.keys())[0]
            target_center = vision_data[target_part_id]['center_mm']
            
            #print(f"Command: PICK PART '{target_part_id}' at ({target_center[0]:.1f}, {target_center[1]:.1f}) mm")
            
            # Send pick command with coordinates to RobotStudio
            command = f"PICK_{target_center[0]:.1f}_{target_center[1]:.1f}"
            if self.send_command(command):
                self._waiting_for_completion = True
                print("⏳ Waiting for RobotStudio to complete PICK operation...")
                if self.wait_for_completion():
                    print("✅ PICK operation completed successfully.")
                else:
                    print("❌ PICK operation failed or timed out.")
                self._waiting_for_completion = False

        elif gesture_id == 2:
            # ID 2: Index + Middle - ROTATE operation
            if not vision_data:
                print("⚠️ Warning: No parts detected by Vision for ROTATE operation.")
                return
            
            # Get the first part detected as target
            target_part_id = list(vision_data.keys())[0]
            target_center = vision_data[target_part_id]['center_mm']
            
            #print(f"Command: ROTATE 90 degree '{target_part_id}' at ({target_center[0]:.1f}, {target_center[1]:.1f}) mm")
            
            # Send rotate command with coordinates to RobotStudio
            command = f"ROTATE_{target_center[0]:.1f}_{target_center[1]:.1f}"
            if self.send_command(command):
                self._waiting_for_completion = True
                print("⏳ Waiting for RobotStudio to complete ROTATE operation...")
                if self.wait_for_completion():
                    print("✅ ROTATE operation completed successfully.")
                else:
                    print("❌ ROTATE operation failed or timed out.")
                self._waiting_for_completion = False

        elif gesture_id == 3:
            # ID 3: Index + Middle + Ring - PLACE operation
           # print(f"Command: PLACE object at predefined location")
            
            # Send place command to RobotStudio
            command = "PLACE"
            if self.send_command(command):
                self._waiting_for_completion = True
                print("⏳ Waiting for RobotStudio to complete PLACE operation...")
                if self.wait_for_completion():
                    print("✅ PLACE operation completed successfully.")
                else:
                    print("❌ PLACE operation failed or timed out.")
                self._waiting_for_completion = False

        # After execution, reset the gesture in shared data
        self.shared_data.reset_gesture()
        self._last_processed_gesture_id = 0
        
        print("------------------------------------------")

    # ... rest of the run() method remains the same

  # In your Communication.py, modify the run() method:

    def run(self):
        print("Communication thread started. Attempting to connect to RobotStudio...")
        
        # Try to connect to RobotStudio
        connection_attempts = 0
        max_attempts = 10
        
        while not self.connected and connection_attempts < max_attempts and self.running:
            if self.connect_to_robot():
                break
            connection_attempts += 1
            print(f"Connection attempt {connection_attempts}/{max_attempts} failed. Retrying in 5 seconds...")
            time.sleep(5)
        
        if not self.connected:
            print("Failed to connect to RobotStudio after multiple attempts.")
            return
        
        # Send ready signal to RobotStudio after connection
        print("Sending PYTHON_READY signal to RobotStudio...")
        self.send_command("PYTHON_READY")
        
        print("Listening for gestures and communicating with RobotStudio...")
        
        while self.running:
            # If waiting for completion, don't process new gestures
            if self._waiting_for_completion:
                time.sleep(0.1)
                continue
            
            # 1. Get current gesture and vision data
            current_gesture_id, _ = self.shared_data.get_gesture()
            vision_data = self.shared_data.get_vision_data()
    
            # 2. Check if a new, non-zero gesture is recognized
            if current_gesture_id > 0 and current_gesture_id != self._last_processed_gesture_id:
                # Store the ID to prevent re-triggering until the gesture is reset
                self._last_processed_gesture_id = current_gesture_id 
                
                # Execute the action
                self._execute_robot_action(current_gesture_id, vision_data)
            
            time.sleep(0.1)
        
    def stop(self):
        self.running = False
        if self.socket:
            self.socket.close()
            print("Socket connection closed.")