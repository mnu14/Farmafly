#include "nep.h"
#include "../Meting_liermotor/Meting_liermotor.ino"
double omw = 0;                       // stand van de trommel
int leesDigitaal(int) { return HIGH; }
void draai(double ms) {
  double einde = nu_ms + ms;
  while (nu_ms < einde) {
    double t = nu_ms;
    loop();
    double oud = omw;
    omw += motorDeel() * 40 * (nu_ms - t) / 60000;    // 40 per minuut bij vol PWM
    if (floor(omw) != floor(oud)) hallFunctie();
  }
}
void typ(const char* s) { Serial.uit = ""; Serial.in += s; Serial.in += "\n"; draai(50); }

int main() {
  setup(); draai(100);
  controle("nulpunt ongeveer 1,67 V", fabs(nulpunt - 1.667) < 0.01);
  typ("op -5"); controle("negatieve PWM geweigerd", toestand == RUST && gezegd("Geweigerd"));
  typ("op 100"); controle("motor start zacht", toestand == DRAAIEN && pwmNu < 20);
  draai(200); controle("na 250 ms ongeveer half", pwmNu > 40 && pwmNu < 60);
  draai(6500);
  controle("stopt na 4 omwentelingen", toestand == RUST && pulsen == 4 && gezegd("aantal omwentelingen"));
  controle("toerental is 40 per minuut", fabs(toerental() - 40) < 1.5);
  controle("I gemiddeld is 2 A", fabs(somI / aantalMetingen - 2) < 0.05);
  controle("energie klopt (24 V x 2 A x tijd)", energie > 200 && energie < 300);
  controle("log met decimale komma", gezegd(";DRAAIEN;100;24,0"));
  typ("omw 0"); typ("tmax 2,5"); controle("tmax met komma", maxTijd == 2.5f);
  typ("neer 30"); draai(1000); controle("neer draait omgekeerd", pwm[6] == 76 && pwm[5] == 0 && stroom < 0);
  draai(2000); controle("stopt op tmax", toestand == RUST && gezegd("tmax bereikt"));
  typ("op 100"); draai(1000); typ("stop"); controle("stop werkt", toestand == RUST && motorDeel() == 0);
  typ("op 100"); draai(1000); I_per_pwm = 8; draai(100);
  controle("te veel stroom geeft FOUT binnen 100 ms", toestand == FOUT && uitgang[7] == LOW);
  I_per_pwm = 2; typ("op 50"); controle("in FOUT start niets", toestand == FOUT);
  typ("reset"); typ("op 100"); draai(1000); U = 0; draai(100);
  controle("noodstop (24 V weg) geeft FOUT", toestand == FOUT);
  U = 24; draai(500); controle("motor start niet vanzelf opnieuw", toestand == FOUT && motorDeel() == 0);
  typ("reset"); typ("op 100"); Serial.open = false; draai(20);
  controle("monitor dicht geeft FOUT", toestand == FOUT); Serial.open = true;
  typ("reset"); sensorLos = true; typ("nul"); typ("op 50");
  controle("losse stroomsensor: start geweigerd", toestand == RUST && gezegd("Geweigerd"));
  printf("%d fouten\n", fouten);
  return fouten != 0;
}
