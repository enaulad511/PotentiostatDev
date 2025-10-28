# Potentiostat
This repository is for connecting the [Arduino MKR Wifi 1010](https://docs.arduino.cc/hardware/mkr-wifi-1010/) to a python [Kivy](https://kivy.org/doc/stable/) app and send information back and forth via BLE or Wifi for reading from a [potentiostat](https://www.palmsens.com/product/oem-emstat-pico-module/) (EmStat Pico).

---

### To get started
1. Clone repository [here](https://github.com/Danie12345/Potentiostat.git)
2. Set up the repository
    1. Generate virtual environment
        ````
        python -m venv .\venv
        ````
    2. Activate virtual environment (always do this before testing or modifying)
        ````
        .\venv\scripts\activate
        ````
    3. Install any or all missing dependencies
        ````
        python -m pip install -r requirements.txt
       ````
3. Add new dependencies
    1. Adding new depencency
        ````
        python -m pip install DEPENDENCY
        ````
    2. Freezing new dependency
        ````
        python -m pip freeze > requirements.txt
        ````
4. Finish working
    1. Deactivate virtual environment when done working
        ````
        deactivate
       ````

5. Building
    1. Run the build command to update your distribution
        ````
        pyinstaller controller.spec
        ````
    2. Open ``/dist`` and run ``controller.exe``

6. Updating build command
    1. For more in-depth builds, run
        ````
        auto-py-to-exe
        ````
    2. **MANUALLY** update the ``controller.spec`` file with any changes that want to be kept from the new build command
---

### Arduino
To work with the arduino, copy and paste the code in ``src/main/bluetooth-sample/bluetooth-sample.ino`` over to the Arduino IDE and upload the code.

You do not need to change this part, unless you wish to modify and test the Arduino side of the code.