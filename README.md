# 🤖 Adaptive Robot Teaching System

# Learning from Demonstration (LfD) for ABB Robots using Hand Gestures
# This project enables an ABB robot to learn and perform tasks by observing human hand gestures, using MediaPipe for gesture recognition and RobotStudio for simulation. It demonstrates a vision-based adaptive teaching system that reduces the need for traditional robot programming.

repository structure

├── RobotStudio/          					# RobotStudio station and modules

├── src/                 						# Python source code

│ 	-  ├── main.py          					# Main gesture recognition and communication script

│ 	-  ├── communication.py 					# Robot communication module

│  	-  └── vision.py        					# Vision and ArUco detection

│  -	  └── storeData.py        			# Data store object class

│  	-  └── handGuestureRecognize.py   # implement the methods to recognize hand guesture

└── README.md            # This file

<img width="209" height="177" alt="image" src="https://github.com/user-attachments/assets/5d5e8b90-be38-4349-8ac9-895411cfe475" />

⚙️ Setup Instructions
-------------------------------------------------------------------------------------------
1. 📥 Download Files
   
Clone or download this repository to your local machine:
git clone https://github.com/thul0002/Adaptive-Robot-Teaching--Learning-from-Human-Demonstrations

cd adaptive-robot-teaching

2. 🐍 Install Python Libraries
Install the required Python packages:
pip install opencv-python numpy mediapipe

3. 🔧 Enable 616-1 PC Interface in RobotStudio
-->Open RobotStudio
-->Go to Controller → Change Options
-->Navigate to Communication → 616-1 PC Interface
-->Enable the option and restart the controller if required
![connection](https://github.com/user-attachments/assets/4407d900-9d18-4ec6-9ceb-266a4a484602)


4. 📦 Extract RobotStudio Files
Unzip the RobotStudio.zip file included in the repository.

5. 🖥️ Load RobotStudio Station
-->Open RobotStudio
-->Click File → Open
-->Navigate to the extracted folder and open the .rspag station file

🚀 Running the Simulation
--------------------------------------------------------------------------------------------
🔗 Network Setup
Before running, check your IP address in your network settings. You will need this for both the Python script and RobotStudio configuration.

1. 🐍 Run Python Main Script
-->python src/main.py

2. 🤖 Run RobotStudio Simulation
-->Start the simulation in RobotStudio by clicking Simulate → Start
-->Ensure the communication module is loaded and active

3. 📸 Camera Feed
Once both systems are running:
-->A camera window will open showing the webcam feed
-->Ensure your hand is visible in frame
-->The system will detect your fingers and display recognition status

4. ✋ Gesture Commands
Use the following hand gestures to control the robot:
# -------------------------------------------------------------------------
# ID1-->Index finger only-->PICK-->Robot picks the object
# ID2-->Index + Middle fingers-->GoToHome-->Robot returns to home position
# ID3-->Index + Middle + Ring fingers-->PLACE-->Robot places the object

🛠 Troubleshooting
Camera not opening: Ensure no other application is using the webcam.
Robot not responding: Check IP settings in both Python and RobotStudio files.
Gesture not recognized: Ensure good lighting and clear hand visibility.

📌 Notes
This project is designed for educational and research purposes.
Make sure your RobotStudio version is compatible with the provided station files.
For real robot deployment, additional safety measures and calibration are required.

📬 Contact
For questions or collaboration, feel free to reach out via LinkedIn or open an issue in this repository.

📄 License
This project is a open-source.





