#include <Arduino.h>
#include <ESP32Servo.h>

// --- BTS7960 Pin Definitions (matches wiring guide) ---
static const int PIN_L_EN   = 25;  // Tied to R_EN and L_EN on Left BTS7960
static const int PIN_L_RPWM = 26;
static const int PIN_L_LPWM = 27;

static const int PIN_R_EN   = 14;  // Tied to R_EN and L_EN on Right BTS7960
static const int PIN_R_RPWM = 12;
static const int PIN_R_LPWM = 13;

static const int PIN_SERVO  = 18;
static const int PIN_BUZZER = 19;
static const int PIN_ZVS_EN = 23;

// --- Servo & Safety Limits ---
static const int SERVO_STOW_ANGLE    = 15;
static const int SERVO_DEPLOY_ANGLE  = 85;
static const uint32_t MAX_ZAP_PULSE_MS  = 650;
static const uint32_t SERIAL_TIMEOUT_MS = 1500;
static const uint32_t PWM_FREQ_HZ       = 1000;
static const uint8_t  PWM_RES_BITS      = 8;

// 4 PWM channels for Left/Right RPWM and LPWM
static const int CH_L_RPWM = 0;
static const int CH_L_LPWM = 1;
static const int CH_R_RPWM = 2;
static const int CH_R_LPWM = 3;

Servo zapServo;
uint32_t lastSerialMs = 0;
String rxBuffer = "";

void setZvsOutput(bool enable) {
  digitalWrite(PIN_ZVS_EN, enable ? HIGH : LOW);
}

void beepWarning(uint16_t durationMs = 120) {
  digitalWrite(PIN_BUZZER, HIGH);
  delay(durationMs);
  digitalWrite(PIN_BUZZER, LOW);
}

void setBts7960Motor(int chRpwm, int chLpwm, int speedPct) {
  speedPct = constrain(speedPct, -100, 100);
  uint8_t duty = map(abs(speedPct), 0, 100, 0, 255);

  if (speedPct > 0) {
    ledcWrite(chRpwm, duty);
    ledcWrite(chLpwm, 0);
  } else if (speedPct < 0) {
    ledcWrite(chRpwm, 0);
    ledcWrite(chLpwm, duty);
  } else {
    ledcWrite(chRpwm, 0);
    ledcWrite(chLpwm, 0);
  }
}

void setMotors(int leftSpeed, int rightSpeed) {
  setBts7960Motor(CH_L_RPWM, CH_L_LPWM, leftSpeed);
  setBts7960Motor(CH_R_RPWM, CH_R_LPWM, rightSpeed);
}

void emergencySafeState() {
  setZvsOutput(false);
  digitalWrite(PIN_BUZZER, LOW);
  setMotors(0, 0);
}

void executeZapSequence(uint32_t deployMs, uint32_t pulseMs, uint32_t dwellMs, uint32_t retractMs) {
  setMotors(0, 0);
  setZvsOutput(false);

  zapServo.write(SERVO_DEPLOY_ANGLE);
  delay(deployMs);

  uint32_t safePulseMs = min(pulseMs, MAX_ZAP_PULSE_MS);
  beepWarning(100);
  setZvsOutput(true);
  delay(safePulseMs);

  setZvsOutput(false);
  delay(dwellMs);

  zapServo.write(SERVO_STOW_ANGLE);
  delay(retractMs);

  lastSerialMs = millis();
}

// Format: CMD,<ACTION>,<LEFT_PCT>,<RIGHT_PCT>,<DEPLOY_S>,<PULSE_S>,<DWELL_S>,<RETRACT_S>
void handleCommandLine(const String& line) {
  String trimmed = line;
  trimmed.trim();
  if (!trimmed.startsWith("CMD,")) return;

  String parts[8];
  int partIdx = 0;
  int start = 0;
  while (partIdx < 8) {
    int comma = trimmed.indexOf(',', start);
    if (comma == -1) {
      parts[partIdx++] = trimmed.substring(start);
      break;
    }
    parts[partIdx++] = trimmed.substring(start, comma);
    start = comma + 1;
  }
  if (partIdx < 8) return;

  String action    = parts[1];
  int leftPct      = parts[2].toInt();
  int rightPct     = parts[3].toInt();
  uint32_t depMs   = (uint32_t)(max(0.0f, parts[4].toFloat()) * 1000.0f);
  uint32_t pulMs   = (uint32_t)(max(0.0f, parts[5].toFloat()) * 1000.0f);
  uint32_t dwlMs   = (uint32_t)(max(0.0f, parts[6].toFloat()) * 1000.0f);
  uint32_t retMs   = (uint32_t)(max(0.0f, parts[7].toFloat()) * 1000.0f);

  lastSerialMs = millis();

  if (action == "HOLD_SAFE") {
    emergencySafeState();
    Serial.println("ACK,HOLD_SAFE");
  } else if (action == "STOP_AND_ZAP") {
    executeZapSequence(depMs, pulMs, dwlMs, retMs);
    Serial.println("ACK,ZAP_DONE");
  } else if (action == "DRIVE_FORWARD") {
    setZvsOutput(false);
    setMotors(leftPct, rightPct);
    Serial.println("ACK,DRIVE");
  } else {
    emergencySafeState();
    Serial.println("ERR,UNKNOWN_ACTION");
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(PIN_L_EN, OUTPUT);
  pinMode(PIN_R_EN, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_ZVS_EN, OUTPUT);

  // Enable both BTS7960 bridges (3.3V logic)
  digitalWrite(PIN_L_EN, HIGH);
  digitalWrite(PIN_R_EN, HIGH);

  emergencySafeState();

  ledcSetup(CH_L_RPWM, PWM_FREQ_HZ, PWM_RES_BITS);
  ledcAttachPin(PIN_L_RPWM, CH_L_RPWM);
  ledcSetup(CH_L_LPWM, PWM_FREQ_HZ, PWM_RES_BITS);
  ledcAttachPin(PIN_L_LPWM, CH_L_LPWM);

  ledcSetup(CH_R_RPWM, PWM_FREQ_HZ, PWM_RES_BITS);
  ledcAttachPin(PIN_R_RPWM, CH_R_RPWM);
  ledcSetup(CH_R_LPWM, PWM_FREQ_HZ, PWM_RES_BITS);
  ledcAttachPin(PIN_R_LPWM, CH_R_LPWM);

  ESP32PWM::allocateTimer(2);
  zapServo.setPeriodHertz(50);
  zapServo.attach(PIN_SERVO, 500, 2400);
  zapServo.write(SERVO_STOW_ANGLE);

  lastSerialMs = millis();
  Serial.println("READY,POTATOBOT_ESP32_BTS7960");
}

void loop() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n') {
      handleCommandLine(rxBuffer);
      rxBuffer = "";
    } else if (c != '\r') {
      rxBuffer += c;
    }
  }

  if (millis() - lastSerialMs > SERIAL_TIMEOUT_MS) {
    emergencySafeState();
  }
}