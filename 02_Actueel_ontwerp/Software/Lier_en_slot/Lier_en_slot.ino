/*
  Farmafly: lier en armslot van de trebuchet
  Bord: Arduino Nano 33 IoT (3,3 V: nooit 5 V op een pin!)

  Verloop:
  RUST -> SPANNEN -> NATREKKEN -> TOUW_LOS -> KLAAR -> LOSSEN -> RUST
  Bij elk probleem: FOUT (motor en solenoïde uit, alleen "reset" helpt).

  Opdrachten (seriële monitor, 115200 baud, regeleinde "Nieuwe regel"):
    span       arm naar beneden trekken tot in het slot
    klaar      de veiligheidspin is weg en iedereen staat veilig
    los        schieten (werkt alleen na "klaar")
    stop       alles stoppen
    reset      na een fout terug naar RUST
    zak        het touw 1 s terugdraaien (arm voorzichtig laten zakken na een fout)
    natrek     arm zit al in het slot: alleen nog natrekken voor de touwlossing
    nul        nulpunt van de stroomsensor opnieuw meten
    imax 3     stroomgrens in ampère
    tmax 10    langste spantijd in seconden
    pwm 60     PWM bij het spannen in %
    status     alle waarden tonen
*/

// ---------- 1. Instellingen ----------
// LET OP: dit zijn voorzichtige startwaarden, GEEN gemeten waarden.
// Meet eerst met Meting_liermotor en vul dan jullie eigen waarden in.
float stroomGrens = 3.0;            // A
float maxSpantijd = 10.0;           // s, later: 1,5 keer de gemeten spantijd
int pwmSpannen = 60;                // %
const int PWM_TRAAG = 25;           // %, voor natrekken en zakken
const unsigned long MAX_NATREK_MS = 1000;
const unsigned long ZAK_MS = 1000;

const unsigned long PULS_MS = 500;  // zo lang krijgt de solenoïde stroom
const unsigned long PAUZE_MS = 3 * PULS_MS;   // op 24 V: hoogstens 25 % van de tijd aan
const unsigned long WACHT_SLOT_MS = 300;      // na de puls moet het slot open zijn

const float MIN_SPANNING = 18.0;    // V, lager = noodstop, zekering of voeding uit
const unsigned long SOFTSTART_MS = 500;
const unsigned long MEET_MS = 20;   // elke 20 ms een meting = 50 per seconde
const unsigned long DENDER_MS = 5;  // een contact telt pas als het 5 ms gelijk blijft
const int MAX_FOUTE_METINGEN = 3;   // 3 metingen na elkaar (60 ms) fout = stoppen
const char DECIMAALTEKEN = ',';     // komma voor een Nederlandstalige Excel

// ---------- 2. Pinnen ----------
const int PIN_SLOT = 3;             // eindeloop 1: arm zit in het slot (NC-contact naar GND)
const int PIN_TOUW = 4;             // eindeloop 2: touw is los (NO-contact naar GND)
const int PIN_MOTOR_OP = 5;         // RPWM van de BTS7960
const int PIN_MOTOR_NEER = 6;       // LPWM van de BTS7960
const int PIN_MOTOR_AAN = 7;        // R_EN en L_EN samen
const int PIN_SOLENOIDE = 8;        // MOSFET-module
const int PIN_STROOM = A1;          // ACS712 via spanningsdeler 10k / 20k
const int PIN_SPANNING = A2;        // 24 V via spanningsdeler 100k / 10k

// ---------- 3. Omrekenen ----------
const float VOLT_PER_STAP = 3.3 / 4095.0;                 // 12 bit
const float DELER_24V = (100.0 + 10.0) / 10.0;            // factor 11
const float DELER_ACS = 20.0 / (10.0 + 20.0);             // factor 2/3
const float VOLT_PER_AMPERE = 0.100 * DELER_ACS;          // ACS712 20 A: 100 mV/A

// ---------- 4. Toestanden ----------
enum Toestand { RUST, SPANNEN, NATREKKEN, TOUW_LOS, KLAAR, LOSSEN, ZAKKEN, FOUT };
const char* const NAAM[] = { "RUST", "SPANNEN", "NATREKKEN", "TOUW_LOS",
                             "KLAAR", "LOSSEN", "ZAKKEN", "FOUT" };
Toestand toestand = RUST;
unsigned long startToestand = 0;    // tijdstip waarop de toestand begon (ms)

// ---------- 5. Meetwaarden ----------
bool slotDicht = false;
bool touwLos = false;
float spanning = 0;                 // V
float stroom = 0;                   // A
float nulpunt = 0;                  // V op de pin bij 0 A
bool nieuweMeting = false;

float somStroom = 0, somSpanning = 0;
int aantalSamples = 0;
unsigned long vorigeMeting = 0;
int teVeelStroom = 0, teWeinigSpanning = 0;

int pwmNu = 0;                      // % die nu op de motor staat
unsigned long startBeurt = 0;       // begin van de spanbeurt
float energie = 0;                  // J
float piekStroom = 0;               // A

bool solenoideAan = false;
bool alGeschoten = false;
unsigned long solenoideUitSinds = 0;

// ---------- 6. Motor en solenoïde ----------
// procent: +100 = vol spannen, -100 = vol terugdraaien, 0 = stoppen.
// Bij 0 sluit de BTS7960 de motor kort: de motor remt.
void motor(int procent) {
  if (procent >= 0) {
    analogWrite(PIN_MOTOR_NEER, 0);
    analogWrite(PIN_MOTOR_OP, procent * 255 / 100);
  } else {
    analogWrite(PIN_MOTOR_OP, 0);
    analogWrite(PIN_MOTOR_NEER, -procent * 255 / 100);
  }
  pwmNu = procent;
}

void solenoide(bool aan) {
  digitalWrite(PIN_SOLENOIDE, aan ? HIGH : LOW);
  if (solenoideAan && !aan) {
    solenoideUitSinds = millis();
    alGeschoten = true;
  }
  solenoideAan = aan;
}

// ---------- 7. Eindelopen ----------
// Een contact dendert: het gaat enkele keren snel open en dicht.
// Een nieuwe stand telt daarom pas als hij 5 ms gelijk blijft.
void leesEindelopen() {
  static unsigned long slotGelijkSinds = 0, touwGelijkSinds = 0;

  // Slot, NC: ingedrukt = contact open = HIGH (door de pull-up)
  bool slotNu = (digitalRead(PIN_SLOT) == HIGH);
  if (slotNu == slotDicht) slotGelijkSinds = millis();
  else if (millis() - slotGelijkSinds >= DENDER_MS) slotDicht = slotNu;

  // Touw, NO: ingedrukt = contact dicht = LOW
  bool touwNu = (digitalRead(PIN_TOUW) == LOW);
  if (touwNu == touwLos) touwGelijkSinds = millis();
  else if (millis() - touwGelijkSinds >= DENDER_MS) touwLos = touwNu;
}

// ---------- 8. Meten ----------
// Neemt bij elke doorgang één sample en maakt elke 20 ms het gemiddelde.
void meet() {
  somStroom += analogRead(PIN_STROOM);
  somSpanning += analogRead(PIN_SPANNING);
  aantalSamples++;

  nieuweMeting = false;
  if (millis() - vorigeMeting < MEET_MS) return;
  float dt = (millis() - vorigeMeting) / 1000.0;
  vorigeMeting = millis();

  float voltStroom = somStroom / aantalSamples * VOLT_PER_STAP;
  stroom = (voltStroom - nulpunt) / VOLT_PER_AMPERE;
  spanning = somSpanning / aantalSamples * VOLT_PER_STAP * DELER_24V;
  somStroom = 0;
  somSpanning = 0;
  aantalSamples = 0;
  nieuweMeting = true;

  if (fabs(stroom) > stroomGrens) teVeelStroom++; else teVeelStroom = 0;
  if (spanning < MIN_SPANNING) teWeinigSpanning++; else teWeinigSpanning = 0;

  if (toestand == SPANNEN || toestand == NATREKKEN) {
    // De sensor meet de motorstroom. De motor krijgt gemiddeld U * PWM.
    energie += spanning * pwmNu / 100.0 * fabs(stroom) * dt;
    if (fabs(stroom) > piekStroom) piekStroom = fabs(stroom);
  }
}

// Meet 200 keer zonder motorstroom. Zo kennen we de spanning bij 0 A.
void meetNulpunt() {
  float som = 0;
  for (int i = 0; i < 200; i++) som += analogRead(PIN_STROOM);
  nulpunt = som / 200 * VOLT_PER_STAP;
  Serial.print("# Nulpunt stroomsensor (V): ");
  Serial.println(nulpunt, 3);
}

// Bij 0 A geeft de ACS712 2,5 V, dus ongeveer 1,67 V na de spanningsdeler.
bool stroomsensorOk() {
  return nulpunt > 1.4 && nulpunt < 1.9;
}

// ---------- 9. Tekst naar de computer ----------
// Regels met # zijn uitleg, de andere regels zijn meetwaarden voor Excel.
void printGetal(float x) {          // 2 cijfers na de komma
  if (x < 0) {
    Serial.print('-');
    x = -x;
  }
  long honderdsten = (long)(x * 100 + 0.5);
  Serial.print(honderdsten / 100);
  Serial.print(DECIMAALTEKEN);
  if (honderdsten % 100 < 10) Serial.print('0');
  Serial.print(honderdsten % 100);
}

void printWaarde(const char* naam, float x) {
  Serial.print("# ");
  Serial.print(naam);
  Serial.print(" = ");
  printGetal(x);
  Serial.println();
}

void logRegel() {
  Serial.print(millis() - startBeurt);
  Serial.print(';');
  Serial.print(NAAM[toestand]);
  Serial.print(';');
  Serial.print(pwmNu);
  Serial.print(';');
  printGetal(spanning);
  Serial.print(';');
  printGetal(stroom);
  Serial.print(';');
  Serial.print(slotDicht ? 1 : 0);
  Serial.print(';');
  Serial.println(touwLos ? 1 : 0);
}

void toonStatus() {
  Serial.print("# Toestand: ");
  Serial.println(NAAM[toestand]);
  Serial.println(slotDicht ? "# Slot: dicht" : "# Slot: open");
  Serial.println(touwLos ? "# Touw: los" : "# Touw: niet los");
  printWaarde("U (V)", spanning);
  printWaarde("I (A)", stroom);
  printWaarde("imax (A)", stroomGrens);
  printWaarde("tmax (s)", maxSpantijd);
  printWaarde("pwm (%)", pwmSpannen);
}

// ---------- 10. Van toestand veranderen ----------
void naar(Toestand nieuw) {
  toestand = nieuw;
  startToestand = millis();
  Serial.print("# -> ");
  Serial.println(NAAM[toestand]);
}

void fout(const char* reden) {
  motor(0);
  digitalWrite(PIN_MOTOR_AAN, LOW);   // de H-brug helemaal uit
  solenoide(false);
  Serial.print("# FOUT: ");
  Serial.println(reden);
  Serial.println("# Zoek eerst de oorzaak en typ dan reset");
  naar(FOUT);
}

// Controles voor elke beweging van de motor
bool motorMag() {
  if (toestand != RUST) {
    Serial.println("# Geweigerd: dit kan alleen vanuit RUST");
  } else if (spanning < MIN_SPANNING) {
    Serial.println("# Geweigerd: geen 24 V (voeding, zekering of noodstop)");
  } else if (!stroomsensorOk()) {
    Serial.println("# Geweigerd: stroomsensor niet in orde. Kijk de draden na en typ nul");
  } else {
    return true;
  }
  return false;
}

void startBeweging(Toestand nieuw) {
  energie = 0;
  piekStroom = 0;
  teVeelStroom = 0;
  teWeinigSpanning = 0;
  startBeurt = millis();
  digitalWrite(PIN_MOTOR_AAN, HIGH);
  naar(nieuw);
  Serial.println("tijd_ms;toestand;pwm;U;I;slot_dicht;touw_los");
}

// ---------- 11. Opdrachten ----------
void opdrachtSpan() {
  if (!motorMag()) return;
  if (slotDicht) Serial.println("# Geweigerd: eindeloop van het slot is ingedrukt of een draad is los");
  else if (touwLos) Serial.println("# Geweigerd: eindeloop van het touw is ingedrukt");
  else startBeweging(SPANNEN);
}

void opdrachtNatrek() {
  if (!motorMag()) return;
  if (!slotDicht) Serial.println("# Geweigerd: de arm zit niet in het slot");
  else startBeweging(NATREKKEN);
}

void opdrachtZak() {
  if (!motorMag()) return;
  if (slotDicht) Serial.println("# Geweigerd: de arm zit in het slot");
  else startBeweging(ZAKKEN);
}

void opdrachtKlaar() {
  if (toestand == TOUW_LOS && touwLos) {
    naar(KLAAR);
    Serial.println("# Klaar om te schieten. Typ los om te schieten of stop om te stoppen");
  } else {
    Serial.println("# Geweigerd: de arm is niet gespannen met het touw los");
  }
}

void opdrachtLos() {
  if (toestand != KLAAR) {
    Serial.println("# Geweigerd: typ eerst klaar");
  } else if (!touwLos) {
    Serial.println("# Geweigerd: het touw is niet los");
  } else if (spanning < MIN_SPANNING) {
    Serial.println("# Geweigerd: geen 24 V (voeding, zekering of noodstop)");
  } else if (alGeschoten && millis() - solenoideUitSinds < PAUZE_MS) {
    Serial.println("# Geweigerd: de solenoide moet nog afkoelen");
  } else {
    startBeurt = millis();
    solenoide(true);
    naar(LOSSEN);
  }
}

void voerUit(char* regel) {
  char* opdracht = strtok(regel, " ");
  char* tekst = strtok(NULL, " ");
  if (opdracht == NULL) return;
  float getal = 0;
  if (tekst != NULL) {
    for (char* c = tekst; *c; c++) if (*c == ',') *c = '.';   // 2,5 mag ook
    getal = atof(tekst);
  }

  if (strcmp(opdracht, "stop") == 0) {
    if (toestand != RUST && toestand != FOUT) fout("opdracht stop");
  }
  else if (strcmp(opdracht, "status") == 0) toonStatus();
  else if (strcmp(opdracht, "span") == 0) opdrachtSpan();
  else if (strcmp(opdracht, "klaar") == 0) opdrachtKlaar();
  else if (strcmp(opdracht, "los") == 0) opdrachtLos();
  else if (strcmp(opdracht, "zak") == 0) opdrachtZak();
  else if (strcmp(opdracht, "natrek") == 0) opdrachtNatrek();
  else if (strcmp(opdracht, "reset") == 0) {
    if (toestand == FOUT) naar(RUST);
    toonStatus();
  }
  else if (toestand != RUST) Serial.println("# Geweigerd: instellen kan alleen in RUST");
  else if (strcmp(opdracht, "nul") == 0) meetNulpunt();
  else if (strcmp(opdracht, "imax") == 0 && getal >= 0.5 && getal <= 15) {
    stroomGrens = getal;
    toonStatus();
  }
  else if (strcmp(opdracht, "tmax") == 0 && getal >= 1 && getal <= 60) {
    maxSpantijd = getal;
    toonStatus();
  }
  else if (strcmp(opdracht, "pwm") == 0 && getal >= 10 && getal <= 100) {
    pwmSpannen = (int)getal;
    toonStatus();
  }
  else Serial.println("# Onbekende opdracht of verkeerde waarde");
}

// Verzamelt letters tot er een nieuwe regel komt. Wacht nooit, dus alles blijft bewaakt.
void leesOpdracht() {
  static char regel[32];
  static int lengte = 0;
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      regel[lengte] = '\0';
      lengte = 0;
      voerUit(regel);
    } else if (lengte < 31) {
      regel[lengte] = tolower(c);
      lengte++;
    }
  }
}

// ---------- 12. De toestanden ----------
// Geeft true als er een fout was. Geldt voor elke toestand waarin de motor draait.
bool motorFout() {
  if (teVeelStroom >= MAX_FOUTE_METINGEN) fout("stroom boven imax");
  else if (teWeinigSpanning >= MAX_FOUTE_METINGEN) fout("24 V weg (noodstop, zekering of voeding)");
  else if (!Serial.dtr()) fout("seriele monitor gesloten");
  else return false;
  return true;
}

void doeSpannen(unsigned long tijd) {
  if (motorFout()) return;
  // Softstart: de PWM stijgt in 0,5 s van 0 naar de gekozen waarde
  if (tijd < SOFTSTART_MS) motor(pwmSpannen * (long)tijd / (long)SOFTSTART_MS);
  else if (pwmNu != pwmSpannen) motor(pwmSpannen);

  if (slotDicht) {
    motor(PWM_TRAAG);
    naar(NATREKKEN);
  }
  else if (touwLos) fout("touw los voor de arm in het slot zit");
  else if (tijd > maxSpantijd * 1000) fout("spannen duurt te lang (tmax)");
}

void doeNatrekken(unsigned long tijd) {
  if (motorFout()) return;
  if (!slotDicht) fout("slot ging open tijdens het natrekken");
  else if (touwLos) {
    motor(0);
    naar(TOUW_LOS);
    printWaarde("tijd spanbeurt (s)", (millis() - startBeurt) / 1000.0);
    printWaarde("E elektrisch (J)", energie);
    printWaarde("I piek (A)", piekStroom);
    Serial.println("# Kijk of het touw echt los is. Haal de veiligheidspin weg, ga achteruit en typ klaar");
  }
  else if (tijd > MAX_NATREK_MS) fout("touw komt niet los");
  else if (pwmNu != PWM_TRAAG) motor(PWM_TRAAG);
}

void doeLossen(unsigned long tijd) {
  if (solenoideAan && (tijd >= PULS_MS || !slotDicht)) solenoide(false);
  if (solenoideAan) return;
  if (!slotDicht) {
    Serial.println("# Geschoten");
    naar(RUST);
  }
  else if (tijd > PULS_MS + WACHT_SLOT_MS) fout("slot bleef dicht na de puls. Steek eerst de veiligheidspin in");
}

void doeZakken(unsigned long tijd) {
  if (motorFout()) return;
  if (tijd > ZAK_MS) {
    motor(0);
    naar(RUST);
  }
  else if (pwmNu != -PWM_TRAAG) motor(-PWM_TRAAG);
}

// ---------- 13. Start en hoofdlus ----------
void setup() {
  // Eerst alles uit, dan pas de pinnen als uitgang
  digitalWrite(PIN_MOTOR_AAN, LOW);
  pinMode(PIN_MOTOR_AAN, OUTPUT);
  digitalWrite(PIN_SOLENOIDE, LOW);
  pinMode(PIN_SOLENOIDE, OUTPUT);
  motor(0);
  pinMode(PIN_SLOT, INPUT_PULLUP);
  pinMode(PIN_TOUW, INPUT_PULLUP);

  analogReadResolution(12);
  Serial.begin(115200);
  while (!Serial) { }               // wachten tot de seriële monitor open is
  Serial.println("# Lier en slot. Opdrachten: span, klaar, los, stop, reset, zak, natrek, nul, imax, tmax, pwm, status");
  meetNulpunt();
  vorigeMeting = millis();
}

void loop() {
  leesOpdracht();
  leesEindelopen();
  meet();

  bool loggen = (toestand == SPANNEN || toestand == NATREKKEN ||
                 toestand == LOSSEN || toestand == ZAKKEN);
  if (loggen && nieuweMeting) logRegel();

  unsigned long tijd = millis() - startToestand;   // tijd in deze toestand
  switch (toestand) {
    case RUST: break;                              // wachten op een opdracht
    case SPANNEN: doeSpannen(tijd); break;
    case NATREKKEN: doeNatrekken(tijd); break;
    case TOUW_LOS:
    case KLAAR:
      if (!slotDicht) fout("slot ging vanzelf open");
      break;
    case LOSSEN: doeLossen(tijd); break;
    case ZAKKEN: doeZakken(tijd); break;
    case FOUT: break;                              // wachten op reset
  }
}
