# vision.py
import cv2
import numpy as np
import threading
import time

class VisionProcessor:
    def __init__(self, shared_data, video_path):
        self.shared_data = shared_data
        self.video_path = video_path
        self.cap = None
        
        # Settings
        self.PLATE_MIN_CM = 4.0
        self.PLATE_MAX_CM = 5.0
        self.MOVE_THRESHOLD_MM = 5.0 
        
        # Globals (for local processing) 
        self.parts = {}  # part_id -> {"center_mm": (x,y), "color": (b,g,r)}
        self.next_part_id = 1
        self.pixels_per_mm = None
        self.aruco_origin = None # (x_pixel, y_pixel) of the origin corner
    
    #Extract average color inside the contour.
    def _get_dominant_color(self, frame, contour):
        mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        cv2.drawContours(mask, [contour], -1, 255, -1)
        mean_val = cv2.mean(frame, mask=mask)
        return tuple(map(int, mean_val[:3]))  # (B,G,R)

    def _color_distance(self, c1, c2):
        return np.linalg.norm(np.array(c1) - np.array(c2))

    #Detect ArUco marker and calculate pixel-to-mm ratio and origin.
    def _detect_aruco(self, frame):
        aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        aruco_params = cv2.aruco.DetectorParameters()
        detector = cv2.aruco.ArucoDetector(aruco_dict, aruco_params)

        corners, ids, _ = detector.detectMarkers(frame)
        
        # Reset scale/origin if no markers are found
        self.pixels_per_mm = None
        self.aruco_origin = None

        if ids is not None and len(corners) > 0:
            # We assume the first detected marker is the reference
            cv2.aruco.drawDetectedMarkers(frame, corners, ids)
            c = corners[0][0] # Corners of the first marker
            
            # The top-left corner is typically c[0]
            self.aruco_origin = tuple(map(int, c[0])) 
            
            # Calculate side length in pixels (distance between c[0] and c[1])
            side_length_pixels = np.linalg.norm(c[0] - c[1])
            
            # Marker size is 50mm (based on original code's ratio calculation)
            self.pixels_per_mm = side_length_pixels / 50.0 
            
            cv2.circle(frame, self.aruco_origin, 5, (255, 0, 0), -1)
            cv2.putText(frame, "Origin", (self.aruco_origin[0]+10, self.aruco_origin[1]+10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
        
        return frame

    #Detect plates and update local state.
    def _detect_plates(self, frame):
        if self.pixels_per_mm is None or self.aruco_origin is None:
            # No reference system, cannot calculate real-world coords
            return frame

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        # Using a fixed threshold and OTSU for initial plate detection
        _, thresh = cv2.threshold(blur, 60, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        current_detected_parts = {}
        
        for cnt in contours:
            approx = cv2.approxPolyDP(cnt, 0.04 * cv2.arcLength(cnt, True), True)
            if len(approx) != 4:
                continue  # Only squares/rectangles

            area = cv2.contourArea(cnt)
            if area < 1000:
                continue

            rect = cv2.minAreaRect(cnt)
            w, h = rect[1]
            if w == 0 or h == 0:
                continue

            # Convert side length to cm
            side_cm = min(w, h) / self.pixels_per_mm / 10.0
            if not (self.PLATE_MIN_CM <= side_cm <= self.PLATE_MAX_CM):
                continue

            # Get center (pixel coordinates)
            M = cv2.moments(cnt)
            if M["m00"] == 0:
                continue
            cx_pix = int(M["m10"] / M["m00"])
            cy_pix = int(M["m01"] / M["m00"])
            
            # Calculate real-world coordinates (mm, relative to ArUco origin)
            ref_cx_mm = (cx_pix - self.aruco_origin[0]) / self.pixels_per_mm
            ref_cy_mm = (cy_pix - self.aruco_origin[1]) / self.pixels_per_mm

            # Get color
            color = self._get_dominant_color(frame, cnt)
            color_str = f"({color[2]},{color[1]},{color[0]})" # Show as RGB

            # Try to match existing part by color
            assigned_id = None
            for pid, data in self.parts.items():
                if self._color_distance(color, data["color"]) < 40:  # match threshold
                    assigned_id = pid
                    old_cx, old_cy = data["center_mm"]
                    dx = ref_cx_mm - old_cx
                    dy = ref_cy_mm - old_cy
                    dist_mm = np.sqrt(dx**2 + dy**2)
                    
                    if dist_mm >= self.MOVE_THRESHOLD_MM:
                        #print(f"[Vision] {pid} moved to ({ref_cx_mm:.1f}, {ref_cy_mm:.1f}) mm")
                        self.parts[pid]["center_mm"] = (ref_cx_mm, ref_cy_mm)
                        self.parts[pid]["color"] = color # Update color in case of slight changes
                    
                    break

            # If new part
            if assigned_id is None:
                pid = f"Part-{self.next_part_id}"
                self.parts[pid] = {"center_mm": (ref_cx_mm, ref_cy_mm), "color": color}
                #print(f"[Vision] {pid} registered at ({ref_cx_mm:.1f}, {ref_cy_mm:.1f}) mm. Color: {color_str}")
                self.next_part_id += 1
                assigned_id = pid
            
            current_detected_parts[assigned_id] = {
                "center_mm": (ref_cx_mm, ref_cy_mm),
                "color": color
            }

            # Draw
            box = cv2.boxPoints(rect)
            box = box.astype(int)
            cv2.drawContours(frame, [box], 0, (0, 255, 0), 2)
            cv2.putText(frame, assigned_id, (cx_pix, cy_pix),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        # Remove parts that are no longer detected (optional, for simplicity we skip this for now)
        
        # Update shared data
        self.shared_data.update_vision_data(current_detected_parts)

        return frame

    #Main loop for the Vision thread.
    def run(self):
        self.cap = cv2.VideoCapture(self.video_path)
        if not self.cap.isOpened():
            print(f"ERROR: Could not open video file: {self.video_path}")
            return
            
        print("Thread started. Processing video.")
        cv2.namedWindow("Vision - Plates", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("Vision - Plates",600, 500)

        while self.cap.isOpened():
            ret, frame = self.cap.read()
            
            if not ret:
                print("End of video stream, restarting.")
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            
            # Process frame
            frame = self._detect_aruco(frame)
            frame = self._detect_plates(frame)

            # Display
            if self.pixels_per_mm:
                cv2.putText(frame, f'Scale: {self.pixels_per_mm:.2f} px/mm', (20, 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
            
            cv2.imshow("Vision - Plates", frame)
            
            # The waitKey is essential for imshow to work.
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
                
        self.cap.release()
        cv2.destroyAllWindows()
        print("[Vision] Thread finished.")