**PROJECT STARK**

STARK is my Jarvis-inspired robotics project. Basically, I'm building a whole hardware-control system where different modules do their own thing but still work together as one system.

Not just some random circuit + code combo. The goal is to get the hardware, firmware and interface talking to each other properly.

<img width="720" height="726" alt="4e060343-deb6-473a-8c36-dc89ba4dff4d_thumb" src="https://github.com/user-attachments/assets/4d1d8977-b280-4208-abce-72971239ca6a" />

**What's packed into it?**

- ESP32: The main controller. Pretty much the brain handling all the hardware operations.
- Firmware: The actual logic that makes everything run.
- Firebase: Handles cloud communication and keeps the interface and firmware synced.
- Interface: The control panel. Send commands, check status and monitor what's happening.
- PCB: Custom electronic layout to bring all the connections together.
- Schematics: Circuit planning and GPIO mapping.
- 3D Enclosure: Custom housing for the electronics.
- BOM: Complete component list and cost breakdown.
  
<img width="720" height="314" alt="b4ec5e60-9a3a-4109-9735-bb1ec2516da4_thumb" src="https://github.com/user-attachments/assets/d6fc7a09-04d1-4405-8318-f57ed54210d8" />

**How to build this thing**

01. Hardware setup

Get the ESP32 and all the required modules ready. Follow the schematics, sort out the GPIO connections and make sure everything's wired correctly.

02. Firmware

Don't throw the entire codebase into one file. Keep it modular.

- "main.cpp" - Main system logic
- "config.h" - Config stuff
- "sensor_manager.cpp" - Handles sensor data
- "actuator_manager.cpp" - Handles outputs
- "firebase_manager.cpp" - Firebase connection
- "command_handler.cpp" - Processes commands
- "communication.cpp" - Handles communication

Basically, every module gets its own job. Way easier to debug later.

03. Firebase

Set up Firebase Realtime Database to exchange commands, responses and device status.

04. Interface

Connect the interface to Firebase. It should let users send commands, check system status and monitor operations.

05. PCB + enclosure

Get the PCB design ready, assemble the electronics and fit everything into the custom 3D enclosure.

<img width="720" height="540" alt="8e94d75a-1bd4-4019-9867-2a3ba4bbe7fe_thumb" src="https://github.com/user-attachments/assets/4d07fb05-cdf6-4aa8-9073-83618c1af5dd" />


06. Testing

Test each module separately first. Fix whatever breaks, check communication and then bring the whole setup together.

What does each part do on its own?

- ESP32: Controls the connected hardware.
- Firmware: Runs the operations and system logic.
- Firebase: Moves data between connected parts.
- Interface: Lets users interact with the system.
- Sensors: Collect real-world data.
- Actuators: Handle physical outputs.
- 
<img width="720" height="540" alt="d08d6f74-dd4b-4093-82ef-e97eb494d59f_thumb" src="https://github.com/user-attachments/assets/89f5e91e-110c-45c7-8f62-88a09b68c46e" />


## Bill of Materials (BOM)

| Product | Quantity | Supplier | Price (USD) |
|---|---:|---|---:|
| ESP32 DevKitC-32E | 1 | Robu.in | $13.44 |
| HC-SR04 Ultrasonic Sensor | 2 | Robu.in | $2.00 |
| PIR Motion Sensor | 1 | Robu.in | $1.50 |
| BME680 Sensor | 1 | Probots India | $11.89 |
| 0.96" OLED Display | 1 | Robu.in | $2.50 |
| INMP441 Microphone | 1 | Amazon India | $4.15 |
| PAM8403 Amplifier | 1 | Robu.in | $1.50 |
| 3W Speaker | 1 | Robu.in | $2.00 |
| Waveshare 7" Touchscreen | 1 | Robocraze | $88.56 |
| SG90 Servo Motor | 2 | Probots India | $2.83 |
| Addressable LED Module | 1 | Robu.in | $4.00 |
| Custom PCB Fabrication | 1 | JLCPCB | $20.00 |
| Printing Legion Grant | 1 | Printing Legion | +$5.00 |

**Total: $159.37 (₹13,388)**

*Conversion: $1 = ₹84.*


**The whole point**

I wanna build something that actually works beyond a screen. Hardware, software, electronics and firmware all working together.
