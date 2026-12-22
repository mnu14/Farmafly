/*
  Farmafly: meting van de liermotor in de testopstelling
  Bord: Arduino Nano 33 IoT (3,3 V: nooit 5 V op een pin!)

  Wat doet dit programma?
  - De motor laten draaien met een zachte start (softstart).
  - Spanning U, stroom I en toerental n meten en 50 keer per seconde loggen.
  - Vanzelf stoppen na een aantal omwentelingen, na een tijd of bij te veel stroom.

  Opdrachten (seriële monitor, 115200 baud, regeleinde "Nieuwe regel"):
    op 60      ophijsen met 60 % PWM
    neer 30    laten zakken met 30 % PWM
    stop       motor stoppen
    nul        nulpunt van de stroomsensor opnieuw meten (motor staat stil)
    imax 3     stroomgrens in ampère
    tmax 8     langste draaitijd in seconden
    omw 4      stoppen na 4 omwentelingen (0 = niet gebruiken)
    status     alle waarden tonen
    reset      na een fout terug naar RUST
*/

// ---------- 1. Instellingen ----------
// LET OP: dit zijn voorzichtige startwaarden, GEEN gemeten waarden.
// Pas ze aan na de eerste metingen.
float stroomGrens = 3.0;            // A
float maxTijd = 8.0;                // s
int maxOmwentelingen = 4;           // 4 omwentelingen = ongeveer 0,54 m touw

const float MIN_SPANNING = 18.0;    // V, lager = noodstop, zekering of voeding uit
const unsigned long SOFTSTART_MS = 500;
const unsigned long MEET_MS = 20;   // elke 20 ms een meting = 50 per seconde
const int MAX_FOUTE_METINGEN = 3;   // 3 metingen na elkaar (60 ms) fout = stoppen
const char DECIMAALTEKEN = ',';     // komma voor een Nederlandstalige Excel

// ---------- 2. Pinnen ----------
const int PIN_HALL = 2;             // hallsensor (interrupt)
const int PIN_MOTOR_OP = 5;         // RPWM van de BTS7960
const int PIN_MOTOR_NEER = 6;       // LPWM van de BTS7960
const int PIN_MOTOR_AAN = 7;        // R_EN en L_EN samen
const int PIN_STROOM = A1;          // ACS712 via spanningsdeler 10k / 20k
const int PIN_SPANNING = A2;        // 24 V via spanningsdeler 100k / 10k

// ---------- 3. Omrekenen ----------
const float VOLT_PER_STAP = 3.3 / 4095.0;                 // 12 bit
const float DELER_24V = (100.0 + 10.0) / 10.0;            // factor 11
const float DELER_ACS = 20.0 / (10.0 + 20.0);             // factor 2/3
const float VOLT_PER_AMPERE = 0.100 * DELER_ACS;          // ACS712 20 A: 100 mV/A

// ---------- 4. Toestanden ----------
enum Toestand { RUST, DRAAIEN, FOUT };
const char* const NAAM[] = { "RUST", "DRAAIEN", "FOUT" };
Toestand toestand = RUST;
unsigned long startToestand = 0;    // tijdstip waarop de toestand begon (ms)

// ---------- 5. Meetwaarden ----------
float spanning = 0;                 // V
float stroom = 0;                   // A
float nulpunt = 0;                  // V op de pin bij 0 A
bool nieuweMeting = false;

float somStroom = 0, somSpanning = 0;
int aantalSamples = 0;
unsigned long vorigeMeting = 0;
int teVeelStroom = 0, teWeinigSpanning = 0;

int doelPwm = 0;                    // % (plus = op, min = neer)
int pwmNu = 0;                      // % die nu op de motor staat

// Voor de samenvatting van een meting (zonder de softstart)
float somU = 0, somI = 0, piekStroom = 0, energie = 0;
long aantalMetingen = 0;

// Deze waarden veranderen in de interrupt, daarom "volatile"
volatile int pulsen = 0;
volatile unsigned long tijdEerstePuls = 0;
volatile unsigned long tijdLaatstePuls = 0;   // microseconden

// ---------- 6. Hallsensor ----------
// Elke keer dat de magneet voorbijkomt, loopt deze functie: 1 puls = 1 omwenteling.
void telPuls() {
  unsigned long nu = micros();
  if (pulsen > 0 && nu - tijdLaatstePuls < 200000) return;  // sneller dan 300 per minuut = storing
  if (pulsen == 0) tijdEerstePuls = nu;
  tijdLaatstePuls = nu;
  pulsen++;
}

// Gemiddeld toerental tussen de eerste en de laatste puls (omwentelingen per minuut)
float toerental() {
  noInterrupts();
  int aantal = pulsen;
  unsigned long duur = tijdLaatstePuls - tijdEerstePuls;
  interrupts();
  if (aantal < 2) return 0;
  return (aantal - 1) * 60000000.0 / duur;
}

// ---------- 7. Motor ----------
// procent: +100 = vol ophijsen, -100 = vol laten zakken, 0 = stoppen.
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

  if (toestand == DRAAIEN) {
    // De sensor meet de motorstroom. De motor krijgt gemiddeld U * PWM.
    energie += spanning * abs(pwmNu) / 100.0 * fabs(stroom) * dt;
    if (fabs(stroom) > piekStroom) piekStroom = fabs(stroom);
    if (millis() - startToestand > SOFTSTART_MS) {
      somU += spanning;
      somI += fabs(stroom);
      aantalMetingen++;
    }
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
  Serial.print(millis() - startToestand);
  Serial.print(';');
  Serial.print(NAAM[toestand]);
  Serial.print(';');
  Serial.print(pwmNu);
  Serial.print(';');
  printGetal(spanning);
  Serial.print(';');
  printGetal(stroom);
  Serial.print(';');
  Serial.println(pulsen);
}

void toonSamenvatting() {
  if (aantalMetingen > 0) {
    printWaarde("U gemiddeld (V)", somU / aantalMetingen);
    printWaarde("I gemiddeld (A)", somI / aantalMetingen);
  }
  printWaarde("I piek (A)", piekStroom);
  printWaarde("n gemiddeld (1/min)", toerental());
  printWaarde("E elektrisch (J)", energie);
  printWaarde("tijd (s)", (millis() - startToestand) / 1000.0);
}

void toonStatus() {
  Serial.print("# Toestand: ");
  Serial.println(NAAM[toestand]);
  printWaarde("U (V)", spanning);
  printWaarde("I (A)", stroom);
  printWaarde("imax (A)", stroomGrens);
  printWaarde("tmax (s)", maxTijd);
  printWaarde("omw", maxOmwentelingen);
}

// ---------- 10. Van toestand veranderen ----------
void naar(Toestand nieuw) {
  toestand = nieuw;
  startToestand = millis();
}

void stopMotor(const char* reden) {
  motor(0);
  Serial.print("# Gestopt: ");
  Serial.println(reden);
  toonSamenvatting();
  naar(RUST);
}

void fout(const char* reden) {
  motor(0);
  digitalWrite(PIN_MOTOR_AAN, LOW);   // de H-brug helemaal uit
  Serial.print("# FOUT: ");
  Serial.println(reden);
  toonSamenvatting();
  Serial.println("# Zoek eerst de oorzaak en typ dan reset");
  naar(FOUT);
}

void start(int procent) {
  if (toestand != RUST) {
    Serial.println("# Geweigerd: de motor draait al of er is een fout");
  } else if (procent == 0 || abs(procent) > 100) {
    Serial.println("# Geweigerd: geef een PWM van 1 tot 100, bijvoorbeeld: op 60");
  } else if (spanning < MIN_SPANNING) {
    Serial.println("# Geweigerd: geen 24 V (voeding, zekering of noodstop)");
  } else if (!stroomsensorOk()) {
    Serial.println("# Geweigerd: stroomsensor niet in orde. Kijk de draden na en typ nul");
  } else {
    noInterrupts();
    pulsen = 0;
    interrupts();
    somU = 0;
    somI = 0;
    aantalMetingen = 0;
    piekStroom = 0;
    energie = 0;
    teVeelStroom = 0;
    teWeinigSpanning = 0;
    doelPwm = procent;
    digitalWrite(PIN_MOTOR_AAN, HIGH);
    naar(DRAAIEN);
    Serial.println("tijd_ms;toestand;pwm;U;I;omwentelingen");
  }
}

// ---------- 11. Opdrachten lezen ----------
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
    if (toestand == DRAAIEN) stopMotor("opdracht stop");
  } else if (strcmp(opdracht, "status") == 0) {
    toonStatus();
  } else if (strcmp(opdracht, "op") == 0) {
    start(getal > 0 ? (int)getal : 0);
  } else if (strcmp(opdracht, "neer") == 0) {
    start(getal > 0 ? -(int)getal : 0);
  } else if (strcmp(opdracht, "reset") == 0) {
    if (toestand == FOUT) naar(RUST);
    toonStatus();
  } else if (toestand == DRAAIEN) {
    Serial.println("# Geweigerd: stop eerst de motor");
  } else if (strcmp(opdracht, "nul") == 0) {
    meetNulpunt();
  } else if (strcmp(opdracht, "imax") == 0 && getal >= 0.5 && getal <= 15) {
    stroomGrens = getal;
    toonStatus();
  } else if (strcmp(opdracht, "tmax") == 0 && getal >= 1 && getal <= 60) {
    maxTijd = getal;
    toonStatus();
  } else if (strcmp(opdracht, "omw") == 0 && tekst != NULL && getal >= 0 && getal <= 100) {
    maxOmwentelingen = (int)getal;
    toonStatus();
  } else {
    Serial.println("# Onbekende opdracht of verkeerde waarde");
  }
}

// Verzamelt letters tot er een nieuwe regel komt. Wacht nooit, dus de motor blijft bewaakt.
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

// ---------- 12. Bewaken tijdens het draaien ----------
void bewaakDraaien() {
  unsigned long tijd = millis() - startToestand;

  // Softstart: de PWM stijgt in 0,5 s van 0 naar de gekozen waarde
  if (tijd < SOFTSTART_MS) motor(doelPwm * (long)tijd / (long)SOFTSTART_MS);
  else if (pwmNu != doelPwm) motor(doelPwm);

  if (teVeelStroom >= MAX_FOUTE_METINGEN) fout("stroom boven imax");
  else if (teWeinigSpanning >= MAX_FOUTE_METINGEN) fout("24 V weg (noodstop, zekering of voeding)");
  else if (!Serial.dtr()) fout("seriele monitor gesloten");
  else if (tijd > maxTijd * 1000) stopMotor("tmax bereikt");
  else if (maxOmwentelingen > 0 && pulsen >= maxOmwentelingen) stopMotor("aantal omwentelingen bereikt");
}

// ---------- 13. Start en hoofdlus ----------
void setup() {
  // Eerst alles uit, dan pas de pinnen als uitgang
  digitalWrite(PIN_MOTOR_AAN, LOW);
  pinMode(PIN_MOTOR_AAN, OUTPUT);
  motor(0);
  pinMode(PIN_HALL, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_HALL), telPuls, FALLING);

  analogReadResolution(12);
  Serial.begin(115200);
  while (!Serial) { }               // wachten tot de seriële monitor open is
  Serial.println("# Meting liermotor. Opdrachten: op, neer, stop, nul, imax, tmax, omw, status, reset");
  meetNulpunt();
  vorigeMeting = millis();
}

void loop() {
  leesOpdracht();
  meet();
  if (toestand == DRAAIEN) {
    if (nieuweMeting) logRegel();
    bewaakDraaien();
  }
}
