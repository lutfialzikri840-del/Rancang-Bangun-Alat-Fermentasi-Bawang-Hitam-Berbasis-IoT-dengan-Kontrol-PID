#include <Wire.h>
#include <Adafruit_SHT31.h>
#include <LiquidCrystal_I2C.h>

// Inisialisasi Sensor dan LCD
Adafruit_SHT31 sht31 = Adafruit_SHT31();
LiquidCrystal_I2C lcd(0x27, 16, 2); 

// --- DEFINISI PIN ---
const int ssrPin = 2;       // Pin ke Kaki 3 (+) SSR
const int relayMist = 4;    // Pin ke Relay Mist Maker

// --- KONFIGURASI TARGET (DISESUAIKAN) ---
const float setPointTemp = 60.0;  // 
const float hysTemp = 0.5;        // 
const float setPointHum = 90.0;   // Target Kelembapan

unsigned long startTime;

void setup() {
  Serial.begin(115200);
  
  // Konfigurasi Output
  pinMode(ssrPin, OUTPUT);
  pinMode(relayMist, OUTPUT);
  digitalWrite(ssrPin, LOW);    
  digitalWrite(relayMist, LOW);

  // Inisialisasi LCD
  Wire.begin(21, 22);
  lcd.init();
  lcd.backlight();
  lcd.setCursor(0,0);
  lcd.print("UJI COBA HEATER");
  lcd.setCursor(0,1);
  lcd.print("SET POINT: 35C");

  // Inisialisasi Sensor
  if (!sht31.begin(0x44)) {
    Serial.println("SENSOR SHT31 TIDAK DITEMUKAN!");
    lcd.clear();
    lcd.print("SENSOR ERROR!");
    while (1); 
  }

  delay(2000);
  lcd.clear();
  startTime = millis();
  
  // Header untuk Excel
  Serial.println("Waktu(s),Suhu(C),Kelembapan(%),Status_SSR");
}

void loop() {
  float t = sht31.readTemperature();
  float h = sht31.readHumidity();

  // Proteksi jika sensor error
  if (isnan(t) || isnan(h)) {
    digitalWrite(ssrPin, LOW);      
    digitalWrite(relayMist, LOW);   
    lcd.setCursor(0,0); lcd.print("SENSOR DISCONNECT");
    return;
  }

  // --- LOGIKA KONTROL HEATER (35.0 C) ---
  if (t >= setPointTemp) {
    digitalWrite(ssrPin, LOW);    // 
  } 
  else if (t < (setPointTemp - hysTemp)) {
    digitalWrite(ssrPin, HIGH);   // 
  }

  // --- LOGIKA KONTROL MIST MAKER ---
  if (h >= setPointHum) {
    digitalWrite(relayMist, LOW); 
  } else {
    digitalWrite(relayMist, HIGH); 
  }

  // --- OUTPUT KE SERIAL MONITOR ---
  unsigned long durasi = (millis() - startTime) / 1000;
  Serial.print(durasi); Serial.print(",");
  Serial.print(t, 2);   Serial.print(",");
  Serial.print(h, 2);   Serial.print(",");
  Serial.println(digitalRead(ssrPin)); 

  // --- OUTPUT KE LCD ---
  lcd.setCursor(0, 0);
  lcd.print("T:"); lcd.print(t, 1); lcd.print("/35 "); // Menampilkan suhu saat ini / target
  lcd.print("C  ");

  lcd.setCursor(0, 1);
  lcd.print("H:"); lcd.print(h, 0); lcd.print("% ");
  lcd.print(digitalRead(ssrPin) ? "[HEAT]" : "[OFF ]"); // Status pemanas di LCD
  lcd.print(" ");

  delay(1000); 
}