// Nagemaakte Arduino voor op de computer. Genoeg om de twee programma's te laten lopen.
#pragma once
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cctype>
#include <string>
using std::abs;
enum { LOW, HIGH };
enum { INPUT, OUTPUT, INPUT_PULLUP };
enum { FALLING = 2 };
const int A1 = 15, A2 = 16;

extern double nu_ms;                  // nagemaakte klok
extern int uitgang[32], pwm[32];      // wat het programma op de pinnen zet
int leesDigitaal(int pin);            // de nagemaakte machine (in de test)
int leesAnaloog(int pin);
extern void (*hallFunctie)();

inline unsigned long millis() { return (unsigned long)nu_ms; }
inline unsigned long micros() { return (unsigned long)(nu_ms * 1000); }
inline void pinMode(int, int) {}
inline void digitalWrite(int p, int w) { uitgang[p] = w; }
inline int digitalRead(int p) { return leesDigitaal(p); }
inline void analogWrite(int p, int w) { pwm[p] = w; }
inline int analogRead(int p) { return leesAnaloog(p); }
inline void analogReadResolution(int) {}
inline int digitalPinToInterrupt(int p) { return p; }
inline void attachInterrupt(int, void (*f)(), int) { hallFunctie = f; }
inline void noInterrupts() {}
inline void interrupts() {}

struct NepSerial {
  std::string in, uit;
  bool open = true;
  void begin(long) {}
  explicit operator bool() { return open; }
  bool operator!() { return !open; }
  bool dtr() { return open; }
  int available() { return (int)in.size(); }
  int read() { char c = in[0]; in.erase(0, 1); return c; }
  void print(const char* s) { uit += s; }
  void print(char c) { uit += c; }
  void print(int x) { uit += std::to_string(x); }
  void print(long x) { uit += std::to_string(x); }
  void print(unsigned long x) { uit += std::to_string(x); }
  void print(double x, int d) { char b[32]; snprintf(b, 32, "%.*f", d, x); uit += b; }
  template <class T> void println(T x) { print(x); uit += "\n"; }
  void println(double x, int d) { print(x, d); uit += "\n"; }
  void println() { uit += "\n"; }
};
extern NepSerial Serial;
