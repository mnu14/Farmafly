// Gedeeld stuk van de twee tests: klok, nagemaakte metingen en controle.
#pragma once
#include "Arduino.h"
double nu_ms = 0;
int uitgang[32], pwm[32];
void (*hallFunctie)() = nullptr;
NepSerial Serial;

double U = 24, I_per_pwm = 2.0;       // 2 A bij vol PWM
bool sensorLos = false;
int fouten = 0;

double motorDeel() {                  // +1 = vol op, -1 = vol neer
  return uitgang[7] ? (pwm[5] - pwm[6]) / 255.0 : 0;
}
int leesAnaloog(int pin) {
  nu_ms += 0.85;                      // zo lang duurt een analogRead ongeveer
  double v = pin == A2 ? U / 11 : sensorLos ? 0 : (2.5 + 0.1 * I_per_pwm * motorDeel()) * 2 / 3;
  return (int)(v / 3.3 * 4095 + 0.5);
}
void controle(const char* wat, bool ok) {
  printf("%s  %s\n", ok ? "OK  " : "FOUT", wat);
  if (!ok) fouten++;
}
bool gezegd(const char* t) { return Serial.uit.find(t) != std::string::npos; }
