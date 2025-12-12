# main.py
import threading
import time
import os

# Import classes from their respective files
from StoreData import StoreData
from HandGestureRecognize import HandGestureRecognizer
from vision import VisionProcessor
from Communication import RobotCommunicator

VIDEO_FILE_PATH = "lab_video.mp4" 

def main():
    # Initialize Shared Data
    shared_data = StoreData()
    print("Shared Data initialized.")

    # Initialize Communication module first to establish connection
    robot_communicator = RobotCommunicator(shared_data)
    
    # Create and Start Communication Thread first
    comm_thread = threading.Thread(target=robot_communicator.run, name="CommunicationThread")
    comm_thread.start()
    
    # Wait a moment for connection attempt
    time.sleep(2)
    
    # Check if connection was successful before starting other threads
    if not robot_communicator.connected:
        print("WARNING: RobotStudio connection failed. Other threads will start anyway.")
    
    # Initialize other modules
    hand_recognizer = HandGestureRecognizer(shared_data)
    
    # Check if the video file exists
    if not os.path.exists(VIDEO_FILE_PATH):
        print(f"\n ERROR: Vision video file not found at: {VIDEO_FILE_PATH}")
        print("Please update VIDEO_FILE_PATH in main.py and ensure the file exists.")
        robot_communicator.stop()
        comm_thread.join(timeout=2)
        return
        
    vision_processor = VisionProcessor(shared_data, VIDEO_FILE_PATH)

    # Create and Start Other Threads
    
    # Hand Gesture Thread (runs its own main loop with imshow)
    hand_thread = threading.Thread(target=hand_recognizer.run, name="HandGestureThread")
    
    # Vision Thread (runs its own main loop with imshow)
    vision_thread = threading.Thread(target=vision_processor.run, name="VisionThread")

    # Start all threads
    hand_thread.start()
    vision_thread.start()

    print("\n All threads started. Waiting for termination...")
    
    # Main Thread Loop (for monitoring/cleanup)
    try:
        while hand_thread.is_alive() and vision_thread.is_alive():
            
            # Simple status check print
            gesture_id, gesture_name = shared_data.get_gesture()
            vision_data = shared_data.get_vision_data()
            
            # Print a status line every 2 seconds
            if time.time() % 2 < 0.1: 
                connection_status = "Connected" if robot_communicator.connected else "Disconnected"
                print(f" Gesture: ID {gesture_id} ({gesture_name}) | Parts Detected: {len(vision_data)} | Robot: {connection_status}")
                
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n Received KeyboardInterrupt. Shutting down threads...")
    
    # Cleanup and Join Threads
    
    # Stop the communicator's loop
    robot_communicator.stop()

    # The HandGesture and Vision threads are terminated when the user presses 'q' 
    # in their respective OpenCV windows, but we join them here to wait.
    hand_thread.join(timeout=2)
    vision_thread.join(timeout=2)
    comm_thread.join(timeout=2)

    print(" All threads successfully terminated.")

# And place a video file at the path defined by VIDEO_FILE_PATH
if __name__ == "__main__":
    main()