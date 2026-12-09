#include <Arduino.h>
#include <ESP32Servo.h>

// --- Pin Definitions (adjust to match your wiring) ---
static const int PIN_L_PWM = 25;
static const int PIN_L_IN1 = 26;
static const int PIN_L_IN2 = 27;

static const int PIN_R_PWM = 32;
static const int PIN_R_IN1 = 33;
static const int PIN_R_IN2 = 14;

static const int PIN_SERVO  = 18;  // MG996R control signal (use dedicated 5V-6V BEC/rail)
static const int PIN_ZVS_EN = 23;  // Opto-isolated gate/relay trigger for ZVS HV module (ACTIVE HIGH)

// --- Servo Angles (tune for your 7.6 cm arm & chassis clearance) ---
static const int SERVO_STOW_ANGLE   = 15;
static const int SERVO_DEPLOY_ANGLE = 85;

// --- Hard Safety Limits ---
static const uint32_t MAX_ZAP_PULSE_MS   = 650;   // Hard cap on ZVS ON time
static const uint32_t SERIAL_TIMEOUT_MS  = 1500;  // Safe stop if Pi stops sending commands
static const uint32_t PWM_FREQ_HZ        = 1000;
static const uint8_t  PWM_RES_BITS       = 8;

static const int CH_L_PWM = 0;
static const int CH_R_PWM = 1;

Servo zapServo;
uint32_t lastSerialMs = 0;
String rxBuffer = "";

void setZvsOutput(bool enable) {
  digitalWrite(PIN_ZVS_EN, enable ? HIGH : LOW);
}

void setSingleMotor(int pwmCh, int in1Pin, int in2Pin, int speedPct) {
  speedPct = constrain(speedPct, -100, 100);
  if (speedPct == 0) {
    digitalWrite(in1Pin, LOW);
    digitalWrite(in2Pin, LOW);
    ledcWrite(pwmCh, 0);
    return;
  }

  bool forward = (speedPct > 0);
  digitalWrite(in1Pin, forward ? HIGH : LOW);
  digitalWrite(in2Pin, forward ? LOW : HIGH);

  uint8_t duty = map(abs(speedPct), 0, 100, 0, 255);
  ledcWrite(pwmCh, duty);
}

void setMotors(int leftSpeed, int rightSpeed) {
  setSingleMotor(CH_L_PWM, PIN_L_IN1, PIN_L_IN2, leftSpeed);
  setSingleMotor(CH_R_PWM, PIN_R_IN1, PIN_R_IN2, rightSpeed);
}

void emergencySafeState() {
  setZvsOutput(false);
  setMotors(0, 0);
}

void executeZapSequence(uint32_t deployMs, uint32_t pulseMs, uint32_t dwellMs, uint32_t retractMs) {
  // Always stop motors and ensure ZVS starts OFF
  setMotors(0, 0);
  setZvsOutput(false);

  // 1. Lower MG996R 7.6 cm arm into zapping position
  zapServo.write(SERVO_DEPLOY_ANGLE);
  delay(deployMs);

  // 2. Fire ZVS module while arm is stationary (hard-capped for safety)
  uint32_t safePulseMs = min(pulseMs, MAX_ZAP_PULSE_MS);
  setZvsOutput(true);
  delay(safePulseMs);

  // 3. Cut ZVS power first, then allow residual HV/arc bleed before lifting arm
  setZvsOutput(false);
  delay(dwellMs);

  // 4. Retract servo arm back to stowed travel angle
  zapServo.write(SERVO_STOW_ANGLE);
  delay(retractMs);

  lastSerialMs = millis();
}

// Expected format:
// CMD,<ACTION>,<LEFT_PCT>,<RIGHT_PCT>,<DEPLOY_S>,<PULSE_S>,<DWELL_S>,<RETRACT_S>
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

  pinMode(PIN_L_IN1, OUTPUT);
  pinMode(PIN_L_IN2, OUTPUT);
  pinMode(PIN_R_IN1, OUTPUT);
  pinMode(PIN_R_IN2, OUTPUT);
  pinMode(PIN_ZVS_EN, OUTPUT);

  emergencySafeState();

  ledcSetup(CH_L_PWM, PWM_FREQ_HZ, PWM_RES_BITS);
  ledcAttachPin(PIN_L_PWM, CH_L_PWM);

  ledcSetup(CH_R_PWM, PWM_FREQ_HZ, PWM_RES_BITS);
  ledcAttachPin(PIN_R_PWM, CH_R_PWM);

  ESP32PWM::allocateTimer(2);
  zapServo.setPeriodHertz(50);
  zapServo.attach(PIN_SERVO, 500, 2400);
  zapServo.write(SERVO_STOW_ANGLE);

  lastSerialMs = millis();
  Serial.println("READY,POTATOBOT_ESP32");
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
