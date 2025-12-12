# StoreData.py
import threading
import numpy as np

#Shared data storage class for Vision and HandGesture threads.
#Uses threading.Lock for thread-safe access to shared data.
class StoreData:
    
    def __init__(self):
        # Vision Data
        # Stores detected objects: part_id -> {"center_mm": (x, y), "color": (b, g, r)}
        self._vision_data = {}
        self._vision_lock = threading.Lock()
        
        # Hand Gesture Data
        self._gesture_id = 0
        self._gesture_name = "None"
        self._gesture_lock = threading.Lock()
        
    # --- Vision Data Methods ---
    #Update the stored vision data (thread-safe).
    def update_vision_data(self, new_data):

        with self._vision_lock:
            self._vision_data = new_data
    
    #Retrieve the current vision data (thread-safe).
    def get_vision_data(self):
        with self._vision_lock:
            # Return a copy to prevent external modification
            return self._vision_data.copy()

    # --- Hand Gesture Data Methods ---
    #Set the current recognized gesture (thread-safe)
    def set_gesture(self, gesture_id, gesture_name):
        with self._gesture_lock:
            self._gesture_id = gesture_id
            self._gesture_name = gesture_name

    #Retrieve the current recognized gesture (thread-safe)
    def get_gesture(self):
        with self._gesture_lock:
            return self._gesture_id, self._gesture_name
    
    #Reset the gesture (e.g., after an action is performed).
    def reset_gesture(self):
        with self._gesture_lock:
            self._gesture_id = 0
            self._gesture_name = "None"
            print("\n Gesture data reset.")