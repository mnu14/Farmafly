#include "nep.h"
#include "../Lier_en_slot/Lier_en_slot.ino"
double pos = 0;                       // mm touw. 300 = slot dicht, 303,5 = touw los
bool slotVast = false, slotDraadLos = false, touwDraadLos = false, slotKlem = false;
int leesDigitaal(int pin) {
  if (pin == 3) return (slotVast || slotDraadLos) ? HIGH : LOW;
  return (pos >= 303.5 && !touwDraadLos) ? LOW : HIGH;
}
double pulsBegin = -1, pulsDuur = 0;
void draai(double ms) {
  double einde = nu_ms + ms;
  while (nu_ms < einde) {
    double t = nu_ms;
    loop();
    pos += motorDeel() * 90 * (nu_ms - t) / 1000;     // 90 mm/s bij vol PWM
    if (pos >= 300) slotVast = true;
    if (uitgang[8]) {
      if (pulsBegin < 0) pulsBegin = nu_ms;
      pulsDuur = nu_ms - pulsBegin;
      if (!slotKlem && pulsDuur > 100) { slotVast = false; pos = 0; }
    } else pulsBegin = -1;
  }
}
void typ(const char* s) { Serial.uit = ""; Serial.in += s; Serial.in += "\n"; draai(30); }
void spanTotLos() { typ("span"); draai(8000); }

int main() {
  setup(); draai(100);
  typ("los"); controle("los in RUST geweigerd", toestand == RUST && uitgang[8] == 0);
  typ("klaar"); controle("klaar in RUST geweigerd", toestand == RUST);
  spanTotLos();
  controle("volledige spanbeurt eindigt in TOUW_LOS", toestand == TOUW_LOS && motorDeel() == 0);
  controle("natrekken gaat hoogstens 2 mm te ver", pos < 305.5);
  typ("los"); controle("los zonder klaar geweigerd", toestand == TOUW_LOS && uitgang[8] == 0);
  typ("klaar"); typ("span"); controle("span in KLAAR geweigerd", toestand == KLAAR);
  typ("los"); draai(1000);
  controle("schot, terug in RUST, solenoide uit", toestand == RUST && uitgang[8] == 0 && gezegd("Geschoten"));

  spanTotLos(); typ("klaar"); slotKlem = true; typ("los"); draai(1000);
  controle("slot klemt: FOUT, puls ongeveer 0,5 s", toestand == FOUT && uitgang[8] == 0 && pulsDuur < 520);
  typ("reset"); typ("natrek"); typ("klaar"); slotKlem = false; typ("los");
  controle("te snel opnieuw: solenoide koelt af", toestand == KLAAR && gezegd("afkoelen"));
  draai(1500); typ("los"); draai(1000); controle("na de pauze lukt het", toestand == RUST);

  typ("span"); draai(1000); typ("stop"); controle("stop tijdens spannen", toestand == FOUT && motorDeel() == 0);
  typ("reset"); double p = pos; typ("zak"); draai(1500);
  controle("zak: korte tijd terug, dan RUST", toestand == RUST && pos < p - 10 && pos > p - 30);
  typ("span"); draai(1000); I_per_pwm = 10; draai(100);
  controle("te veel stroom geeft FOUT", toestand == FOUT); I_per_pwm = 2;
  typ("reset"); typ("span"); draai(500); U = 0; draai(100);
  controle("noodstop geeft FOUT", toestand == FOUT); U = 24;
  typ("reset"); pos = 0; typ("tmax 2"); typ("span"); draai(2100);
  controle("te lang spannen geeft FOUT", toestand == FOUT && gezegd("tmax"));
  typ("reset"); typ("tmax 10"); slotDraadLos = true; draai(20); typ("span");
  controle("losse draad slot: span geweigerd", toestand == RUST && gezegd("Geweigerd")); 
  slotDraadLos = false; draai(20); typ("span"); draai(500); slotDraadLos = true; draai(1200);
  controle("draad slot breekt tijdens spannen: FOUT", toestand == FOUT);
  slotDraadLos = false; typ("reset"); touwDraadLos = true; spanTotLos();
  controle("losse draad touw: nooit KLAAR, wel FOUT", toestand == FOUT && gezegd("touw komt niet los"));
  touwDraadLos = false; typ("reset"); typ("natrek"); typ("klaar"); slotVast = false; pos = 0; draai(20);
  controle("slot springt open in KLAAR: FOUT", toestand == FOUT);
  printf("%d fouten\n", fouten);
  return fouten != 0;
}
