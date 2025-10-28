#include <Arduino.h>
#include "MathHelpers.h"
#include "MSComm.h"
#include <ArduinoBLE.h>


// CHUNKING DATA
int packages = 0;
int dataCount = 0; 
int cycles = 2;
int time = 0;
bool continueReading = true;
int package_nr = 0;
int chunkSize = 16;

#define LED_PIN LED_BUILTIN
BLEService myService("19B10000-E8F2-537E-4F6C-D104768A1214");
BLEStringCharacteristic myControlCharacteristic("19B10001-E8F2-537E-4F6C-D104768A1214", BLERead | BLEWrite | BLENotify, 4096);

unsigned long lastActiveTime = 0; 
unsigned long timeoutMillis = 9000;
static String amperageData;
static String voltageData;
static String A;
static String V;


#define DEMO_SELECT 0
#define DEVICE_TYPE DT_ESPICO
#define MSCRIPT_DEV_BAUDRATE 230400
#define SerialMSDev Serial1

int _nDataPoints = 0;
char _versionString[30];

static bool s_printSent = false;
static bool s_printReceived = false;
char const * CMD_VERSION_STRING = "t\n";

// LSV MethodSCRIPT
char METHODSCRIPT[2048] = "e\n"
                             "var c\n"
                             "var p\n"
                             "set_pgstat_chan 1\n"
                             "set_pgstat_mode 0\n"
                             "set_pgstat_chan 0\n"
                             "set_pgstat_mode 2\n"
                             "set_max_bandwidth 240\n"
                             "set_range_minmax da -600m 600m\n"
                             "set_range ba 590u\n"
                             "set_autoranging ba 1152344p 590u\n"
                             "set_e -600m\n"
                             "cell_on\n"
                             "meas_loop_cv p c -600m -600m 600m 10m 100m nscans(3)\n"
                             "pck_start\n"
                             "pck_add p\n"
                             "pck_add c\n"
                             "pck_end\n"
                             "endloop\n"
                             "on_finished:\n"
                             "cell_off\n"
                             "\n";

// The MethodSCRIPT communication object.
MSComm _msComm;

// We have to give MSComm some functions to communicate with the MethodSCRIPT device (in MSCommInit).
// However, because the C compiler doesn't understand C++ classes,
// we must wrap the write/read functions from the Serial class in a normal function first.
// We are using Serial and SerialUSB here, but you can use any serial port.
int write_wrapper(char c) {
  return SerialMSDev.write(c);
}

int read_wrapper() {
  int c = SerialMSDev.read();
  return c;
}

// Verify if connected to known MethodSCRIPT device
int VerifyMSDevice() {
  int i = 0;
  int isConnected = 0;
  RetCode code;

  SendScriptToDevice(CMD_VERSION_STRING);
  while (!SerialMSDev.available());
  while (SerialMSDev.available()) {
    code = ReadBuf(&_msComm, _versionString);
    if (code == CODE_VERSION_RESPONSE) {
      if (strstr(_versionString, "espbl") != NULL) {
        SerialUSB.println("EmStat Pico is connected in boot loader mode.");
        isConnected = 0;

      // Verify if the device is EmStat Pico by looking for "espico" in the version response
      } else if (strstr(_versionString, "espico") != NULL) {
        SerialUSB.println("Connected to EmStat Pico");
        isConnected = 1;
      }
      else if (strstr(_versionString, "es4_lr") != NULL) {
        SerialUSB.println("Connected to EmStat4 LR");
        isConnected = 1;
      }
      else if (strstr(_versionString, "es4_hr") != NULL) {
        SerialUSB.println("Connected to EmStat4 HR");
        isConnected = 1;
      }
      else if (strstr(_versionString, "es4_bl") != NULL) {
        SerialUSB.println("Connected to EmStat4 Bootloader");
        isConnected = 0;
      }

    //Read until end of response and break
    } else if(strstr(_versionString, "*\n") != NULL) {
      break;

    } else {
      SerialUSB.println("Connected device is not MethodSCRIPT device");
      isConnected = 0;
    }
    delay(20);
  }
  return isConnected;
}

// The MethodSCRIPT is sent to the device through the Serial port
void SendScriptToDevice(char const * scriptText) {
  WriteStr(&_msComm, scriptText);
}

///
/// Print one MethodSCRIPT output subpackage on the console.
///
/// parameters:
///   subpackage The subpackage to process
///
void PrintSubpackage(const MscrSubPackage subpackage) {
  // Print subpackage label
  int code = subpackage.variable_type;
  char buffer[11];
  if (code == MSCR_VT_CURRENT || code == MSCR_VT_CURRENT_GENERIC1 || code == MSCR_VT_CURRENT_GENERIC2 || code == MSCR_VT_CURRENT_GENERIC3 || code == MSCR_VT_CURRENT_GENERIC4) {
    const char* valueStr = sci(subpackage.value, 3);
    A.concat(valueStr);
  } else if (code == MSCR_VT_CELL_SET_POTENTIAL) {
    const char* valueStr = sci(subpackage.value, 3);
    V.concat(valueStr);
  }

  // Print metadata
  // Note a value of <0 indicates it was provided in the MethodSCRIPT output

  // `Status` field metadata
  if (subpackage.metadata.status >= 0) {
    char const * status_str;
    if (subpackage.metadata.status == 0) {
      status_str = StatusToString((Status)0);
    } else {
      // The `status` field is a bitmask, so we have to check every bit separately.
      // Only print the first flag that was set to keep the output readable.
      for (int i = 0; i < 31; i++) {
        if ((subpackage.metadata.status & (1 << i)) != 0) {
          status_str = StatusToString((Status)(1 << i));
          break;
        }
      }
    }

    char formatted_srt[64];
    snprintf(formatted_srt, 64, "\tstatus: %-20s", status_str);
    SerialUSB.print(formatted_srt);
  }

  if (subpackage.metadata.range >= 0) {
    char const * range_str = range_to_string(subpackage.metadata.range, (VarType)subpackage.variable_type);
    SerialUSB.print("\tRange: ");
    SerialUSB.print(range_str);
  }
}

int _outA = 0;
int _outB = 1;
int _outC = 2;

void setup() {
  pinMode(_outA, OUTPUT);
  pinMode(_outB, OUTPUT);
  pinMode(_outC, OUTPUT);
  // Start with all pins LOW
  digitalWrite(_outA, LOW);
  digitalWrite(_outB, LOW);
  digitalWrite(_outC, LOW);

  // amperageData.reserve(512);
  voltageData.reserve(512);
  A.reserve(20);
  V.reserve(20);
  Serial.begin(9600);
  delay(500);
  if (!BLE.begin()) {
    while (1);
  }
  BLE.setLocalName("ArduinoBLE");
  BLE.setAdvertisedService(myService);
  BLEDescriptor descriptionDescriptor("2901", "arduino_uuids");
  myControlCharacteristic.addDescriptor(descriptionDescriptor);
  myService.addCharacteristic(myControlCharacteristic);
  BLE.addService(myService);
  BLE.advertise();
  
  SerialUSB.begin(230400);
  SerialMSDev.begin(MSCRIPT_DEV_BAUDRATE);
  // SendScriptToDevice(METHODSCRIPT); // Send base methodscript, can be changed dynamically whilst running app
}

RetCode MSDev_loop() {
  MscrPackage package;
  char current[20];
  char readingStatus[16];
  RetCode _code;
  // If we have any buffered messages waiting for us
  int packageSize = 20;
  while (SerialMSDev.available()) {
    if (!continueReading) {
      break;
    }
    // Read from the device and parses the response
    RetCode code = ReceivePackage(&_msComm, &package);
    _code = code;
    switch (code) {
    case CODE_RESPONSE_BEGIN: // Measurement response begins
      SerialUSB.println();
      SerialUSB.print("Response begin");
      SerialUSB.println();
      break;
    case CODE_MEASURING:
      SerialUSB.println();
      SerialUSB.print("Measuring...");
      SerialUSB.println();
      package_nr = 0;
      break;
    case CODE_OK: // Received valid package, print it.
      if (package_nr++ == 0) {
        SerialUSB.println();
        SerialUSB.println("Receiving measurement response:");
        voltageData.concat("|cycle|");
      }
      // Print package index (starting at 1 on the console)
      SerialUSB.print(package_nr);
      // Print all subpackages in
      for (int i = 0; i < package.nr_of_subpackages; i++) {
        PrintSubpackage(package.subpackages[i]);
        packages++;
      }
      delay(1);
      if (V != "" && A != "") {
        voltageData.concat("[" + V + "," + A + "],");
        A.remove(0);
        V.remove(0);
      }
      if ((packages)%chunkSize == 0) {
        sendFloatArrays();
      }
      SerialUSB.println();
      break;
    case CODE_MEASUREMENT_DONE: // Measurement loop complete
      SerialUSB.println();
      SerialUSB.println("Measurement completed.");
      sendFloatArrays();
      break;
    case CODE_RESPONSE_END: // Measurement response end
      SerialUSB.print(package_nr);
      SerialUSB.println(" data point(s) received.");
      break;
    default: // Failed to parse or identify package
      SerialUSB.println();
      SerialUSB.print("Failed to parse package: ");
      SerialUSB.println(code);
    }
  }
  return _code;
}

void sendFloatArrays() {
  SerialUSB.print(voltageData);
  // SerialUSB.println(amperageData);
  if (voltageData == "") return;
  SerialUSB.print("\nqueueing sub-chunk...");
  SerialUSB.print("\n");
  SerialUSB.println(voltageData.length());
  myControlCharacteristic.writeValue(voltageData);
  voltageData.remove(0);
  BLE.poll();
  SerialUSB.print("\nsent sub-chunk: ");
  SerialUSB.print((packages/chunkSize) - 1);
  SerialUSB.print("\n");
}

void RUN_CYCLES_NOW() {
  RetCode code = CODE_RESPONSE_BEGIN;
  delay(100);
  int start = millis();
  while (1) {
    time = millis() - start;
    code = MSDev_loop();
    if (time > 180000 || code == CODE_RESPONSE_END || code < (RetCode)0 ) {
      break;
    }
  }
  packages = packages + chunkSize;
  sendFloatArrays();
  delay(100);
  myControlCharacteristic.writeValue("end");
  BLE.poll();
  SerialUSB.println("\n\nFinished running cycles.");
  packages = 0;
}

void FEED_NEW_METHODSCRIPT() {
  myControlCharacteristic.writeValue("ready");
  BLE.poll();
  while (1) {
    BLEDevice central = BLE.central();
    if (central) {
      if (myControlCharacteristic.written()) {
        String data = myControlCharacteristic.value() + "\n\n";
        strcpy(METHODSCRIPT, data.c_str());
        SerialUSB.println(METHODSCRIPT);
        SerialUSB.println("MethodScript updated.");
        delay(10);
        break;
      }
    }
  }
  myControlCharacteristic.writeValue("ready");
}

void ALTER_CHUNK_SIZE() {
  myControlCharacteristic.writeValue("ready");
  BLE.poll();
  while (1) {
    BLEDevice central = BLE.central();
    if (central) {
      if (myControlCharacteristic.written()) {
        String data = myControlCharacteristic.value();
        chunkSize = data.toInt();
        SerialUSB.print("\nChunk Size updated.\n");
        break;
      }
    }
  }
  myControlCharacteristic.writeValue("ready");
}

void SELECT_SOLUTION_NOW() {
  myControlCharacteristic.writeValue("ready");
  BLE.poll();
  while (1) {
    BLEDevice central = BLE.central();
    if (central) {
      if (myControlCharacteristic.written()) {
        int inputNumber = myControlCharacteristic.value().toInt();
        digitalWrite(_outA, (inputNumber & 0b100) ? HIGH : LOW);
        digitalWrite(_outB, (inputNumber & 0b010) ? HIGH : LOW);
        digitalWrite(_outC, (inputNumber & 0b001) ? HIGH : LOW);
        SerialUSB.print("\nSOLUTION IS HERE:\n");
        SerialUSB.print(inputNumber);
        break;
      }
    }
  }
  myControlCharacteristic.writeValue("ready");
}

void loop () {
  BLEDevice central = BLE.central();
  if (central) {
    if (myControlCharacteristic.written()) {
      const String data = myControlCharacteristic.value();
      if (data.startsWith("RCN")) { // RUN CYCLES NOW
        RetCode code = MSCommInit(&_msComm, DEVICE_TYPE, &write_wrapper, &read_wrapper);
        if (code == CODE_OK) {
          if (VerifyMSDevice()) {
            SerialUSB.print(METHODSCRIPT);
            delay(1000);
            SendScriptToDevice(METHODSCRIPT);
            RUN_CYCLES_NOW();
          }
        }
      } else if (data.startsWith("FNM")) { // FEED NEW METHODSCRIPT
        FEED_NEW_METHODSCRIPT();
      } else if (data.startsWith("ACS")) { // ALTER CHUNK SIZE
        ALTER_CHUNK_SIZE();
      } else if (data.startsWith("SSN")) { // SELECT SOLUTION NOW
        SELECT_SOLUTION_NOW();
      }
    }
  }
}

