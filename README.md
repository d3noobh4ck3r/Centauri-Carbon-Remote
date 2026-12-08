Centauri Carbon Remote

📌 Overview
The Application to control your Centauri Carbon 1.
Compatibility: This application is specifically designed to work exclusively with the Elegoo Centauri Carbon (CC1) running either the Original Firmware or OpenCentauri for Canvas full control
Languages: IT,EN,FR,ES,DE

🛠️ Usage
You can install the APK on your device and once its done, you will be able to connect directly to your CC1 from the phone, control and manage the prints, do all you can do on the original WEBUI and even more!

✨ Features
Open the app on the phone, make sure you are connected to the local wifi and can reach your printer, it should automatically be detected, if not type in manually the ip of it and connect.

Main page tab with Webcam view, remote control, autohoming,light control,axis control,fans control,speed preset control,temperature control and overview, function to automatically turn off the light once the print is done.

Files tab with all the files currently loaded on the memory of the printer with preview of name,model,color,nr of layers and many more infos, possibility to choose which side (A or B) to print on, possibility to select if autolevelling needs to be performed as well as timelapse, also if canvas is present you can choose the filament slot to print with (if its a multicolor print select automatic)

Canvas autodetect: If the CANVAS is connected to the printer a new tab will appear automatically called "canvas" where from the phone you will be able to see which colors and materials are currently loaded and selected on the printer, but you will not be able to change it from the app itself. 
(you will see a message on the screen stating that the canvas server is missing)

It is however possible to "unlock" this funcionality as its indicated in the canvas tab, you can press the button and follow the automated procedure which will guide you step by step, you MUST have the opencentauri fw in order for this to work, since it will ssh connect to the printer and will copy the canvas_server.py and the HTML on the internal memory of the printer and will set the canvas_server.py to autostart when the printer is powered up. (For the ones who are wondering, if you revert from the Opencentauri to the Stock FW, these 2 files will also get wiped automatically, so it will fully revert like original automatically)

You can also do this on your own by hand via ssh, the files are attached for this reason, but its more convinient to let the app do it since its automated.

Even if you do not install the canvas_server.py or OpenCentauri you still be able to use the app or the HTML attached (webgui) which is local, so you will only need to open it, go in the settings tab and set the ip of you printer and save it and you will have a more complete webUI (mainsail style).
If you install it via the app instead, you will be able to access the "new" web ui by putting in the URL your printer ip+:8080 which is the STD port for the canvas_server.py, so for example 192.168.1.150:8080 and it will open up directly the new WEBUI
Created by Dave IT.

WEB UI:
<img width="1908" height="943" alt="image" src="https://github.com/user-attachments/assets/7638e786-59b9-4ca8-815c-69a990c23030" />

Android APP:

<img width="605" height="1280" alt="image" src="https://github.com/user-attachments/assets/1ee57744-798d-4446-b741-64f8c16f5670" />


Android APP Canvas:

<img width="605" height="1280" alt="image" src="https://github.com/user-attachments/assets/83570a4b-e00a-420c-b00b-5ba589fe233f" />

<img width="639" height="1280" alt="image" src="https://github.com/user-attachments/assets/338a4f75-9210-4611-9b7f-79cf9ee195d1" />

