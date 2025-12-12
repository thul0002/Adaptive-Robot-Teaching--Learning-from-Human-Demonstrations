# HandGestureRecognize.py
import cv2
import mediapipe as mp
import time
import threading

class HandGestureRecognizer:
    def __init__(self, shared_data):
        self.shared_data = shared_data
        self.mp_hands = mp.solutions.hands
        # Using simple cv2.VideoCapture(0) for simplicity. You might need to
        # use the initialize_camera function from your original code if issues persist.
        self.cap = cv2.VideoCapture(0) 
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        if not self.cap.isOpened():
            print("ERROR: Could not open camera for HandGestureRecognizer.")
            self.cap = None

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        self.mp_draw = mp.solutions.drawing_utils

    def check_finger_states(self, landmarks):
        """
        Check which fingers are extended using a more robust comparison 
        (Tip vs. MCP joint Y-coordinate).
        """
        finger_tips = [4, 8, 12, 16, 20]  # Thumb, Index, Middle, Ring, Pinky
        # Important: Re-introduce MCP joints for robust check
        finger_mcps = [2, 5, 9, 13, 17]  # MCP joints
        
        finger_states = {
            'thumb': False,
            'index': False,
            'middle': False,
            'ring': False,
            'pinky': False
        }
        
        # Check non-thumb fingers (Index to Pinky)
        for i, finger in enumerate(['index', 'middle', 'ring', 'pinky']):
            tip_idx = finger_tips[i + 1]
            mcp_idx = finger_mcps[i + 1]
            
            tip = landmarks.landmark[tip_idx]
            mcp = landmarks.landmark[mcp_idx]
            
            # Robust check: Tip must be significantly higher (smaller Y) than MCP.
            # This works reliably for an upright hand.
            if tip.y < mcp.y:
                finger_states[finger] = True
                
        # Special case for thumb (Landmark 4 is tip, 3 is IP, 2 is MCP)
        thumb_tip = landmarks.landmark[4]
        thumb_ip = landmarks.landmark[3]
        thumb_mcp = landmarks.landmark[2]
        
        # Check thumb extension relative to the hand. We check if the tip (4) is further
        # from the hand (wrist 0) than the IP joint (3). A simplified X-comparison is often used.
        # For a right hand, extended thumb tip X will be smaller than IP X (usually).
        # For a left hand, extended thumb tip X will be larger than IP X (usually).
        # Let's use the X distance from the MCP (2) as a simple check for extension:
        if abs(thumb_tip.x - thumb_ip.x) > 0.04: # Threshold for extension (adjust as needed)
            # This checks if the tip is extended laterally from the inner joint.
            finger_states['thumb'] = True
             
        return finger_states

    def identify_gesture(self, finger_states):
        """
        Identify gesture based on finger combinations.
        New Gestures:
        ID 1: Index Only (Index True, others False)
        ID 2: Index + Middle (Index, Middle True, others False)
        ID 3: Index + Middle + Ring (Index, Middle, Ring True, others False)
        """
        thumb = finger_states['thumb']
        index = finger_states['index']
        middle = finger_states['middle']
        ring = finger_states['ring']
        pinky = finger_states['pinky']
        
        # ID 1: Index Only
        if index and not thumb and not middle and not ring and not pinky:
            return 1, "Index Only (PICK)"
        
        # ID 2: Index + Middle
        elif index and middle and not thumb and not ring and not pinky:
            return 2, "Index + Middle (ROTATE)"
            
        # ID 3: Index + Middle + Ring
        elif index and middle and ring and not thumb and not pinky:
            return 3, "Index + Middle + Ring (PLACE)"

        # Check for a 'Fist' (all closed) - useful for "No Gesture"
        if not thumb and not index and not middle and not ring and not pinky:
            return 0, "No Gesture / Fist"
            
        # Fallback
        return 0, "Unknown Gesture"

    def process_frame(self, frame):
        """Process a single frame and return gesture information"""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        gesture_id = 0
        gesture_name = "No Hand Detected"
        
        if results.multi_hand_landmarks:
            # We only process the first hand detected (max_num_hands=1)
            hand_landmarks = results.multi_hand_landmarks[0]
            
            # Draw hand landmarks
            self.mp_draw.draw_landmarks(
                frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
            
            # Get finger states
            finger_states = self.check_finger_states(hand_landmarks)
            
            # Identify gesture
            gesture_id, gesture_name = self.identify_gesture(finger_states)
            
        return frame, gesture_id, gesture_name

    def run(self):
        """Main loop for the Hand Gesture Recognition thread."""
        if not self.cap:
            print(" Thread failed to start due to camera error.")
            return

        print(" Thread started. Press 'q' in the CV window to quit.")
        
        while self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                print(" Failed to grab frame.")
                time.sleep(1)
                continue
            
            # Flip frame horizontally for mirror effect
            frame = cv2.flip(frame, 1)
            
            # Process frame
            processed_frame, gesture_id, gesture_name = self.process_frame(frame)
            
            # Update shared data
            self.shared_data.set_gesture(gesture_id, gesture_name)
            
            # --- Display ---
            text_color = (0, 255, 0) if gesture_id > 0 else (0, 0, 255)
            
            cv2.putText(processed_frame, f'ID: {gesture_id} - {gesture_name}', (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, text_color, 2)
            cv2.putText(processed_frame, "Press 'q' to quit", (20, processed_frame.shape[0] - 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                        
            cv2.imshow('Hand Gesture Recognition', processed_frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        self.cap.release()
        cv2.destroyAllWindows()
        print("[HandGesture] Thread finished.")