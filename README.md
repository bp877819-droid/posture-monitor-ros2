![Header](header.png.jpeg)

# 🤖 ROS2 + ESP32 Posture Monitoring System
**Project MK Robotika Medis**

## 👥 Anggota Kelompok
| Nama | NIM |
| :--- | :--- |
| Bintang Putra Gunawan | 123430028 |
| Aisyah Ratu Pratiwi | 123430106 |
| Gusti Ayu Tegar Ikhtiari Emily | 123430038 |

---

## 📌 Pendahuluan
Sistem ini merupakan implementasi **ROS2 Jazzy** dengan integrasi **ESP32** dan sensor inersia **MPU-6050** sebagai perangkat *embedded* untuk memantau postur tubuh serta mendeteksi risiko jatuh secara *real-time*, yang disusun untuk memenuhi tugas mata kuliah **Robotika Medis**.

Dalam project ini:
- **ESP32** membaca data akselerometer sumbu X, Y, Z dari **MPU-6050** secara langsung melalui komunikasi I2C (`Wire.h`, alamat `0x68`), menghitung sudut *pitch* dan *roll*, serta mengaktifkan **buzzer** di `GPIO 13` apabila kemiringan melebihi `45°`.
- **Node Publisher (`mpu_publisher`)** pada Ubuntu (WSL) membaca data serial `pitch,roll` dari ESP32 melalui port `/dev/ttyUSB0` dan mem-publish ke topic `/patient_posture` (`geometry_msgs/msg/Vector3`).
- **Node Subscriber (`posture_subscriber`)** menerima data dari topic `/patient_posture`, mengklasifikasikan status postur ke dalam 6 kondisi, dan menampilkannya secara *real-time* di terminal.

---

## 🧩 Diagram Blok Sistem
Diagram blok berikut menunjukkan alur kerja sistem **ROS2 + ESP32 Posture Monitoring System**, mulai dari akuisisi sensor MPU-6050, pemrosesan di ESP32, penerusan serial via `usbipd`, hingga komunikasi dua node pada ROS2.

![Diagram Blok Sistem](diagramblok.png.jpeg)

---

## 🛠️ LANGKAH-LANGKAH PEMBUATAN SISTEM

### 1 — Persiapan Komponen
| No | Komponen | Jumlah |
| :---: | :--- | :---: |
| 1 | ESP32 Dev Module | 1 |
| 2 | Sensor MPU-6050 (I2C) | 1 |
| 3 | Buzzer Aktif | 1 |
| 4 | Breadboard | 1 |
| 5 | Kabel jumper | Beberapa |
| 6 | Kabel USB Data | 1 |
| 7 | PC Windows + Ubuntu (WSL) + ROS2 Jazzy + `usbipd-win` | 1 |

### 2 — Perakitan MPU-6050 & Buzzer dengan ESP32
**Koneksi Pin:**
| Komponen | Pin Komponen | Pin ESP32 |
| :--- | :---: | :---: |
| MPU-6050 | VCC | 3.3V / VIN |
| MPU-6050 | GND | GND |
| MPU-6050 | SDA | GPIO 21 |
| MPU-6050 | SCL | GPIO 22 |
| Buzzer Aktif | Positif (+) | GPIO 13 |
| Buzzer Aktif | Negatif (-) | GND |

**Program ESP32 (Arduino IDE):**
Menggunakan pustaka `Wire.h` secara langsung pada alamat `0x68` (register `PWR_MGMT_1` = `0x6B` dan data akselerometer mulai `0x3B`):
```cpp
#include <Wire.h>

#define MPU_ADDR 0x68
#define BUZZER_PIN 18
#define TILT_THRESHOLD 45.0

void setup() {
  Serial.begin(115200);
  delay(1000);

  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);

  Wire.begin(21, 22);
  // Bangunkan MPU-6050 dari mode sleep
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x6B); // Register PWR_MGMT_1
  Wire.write(0x00); // Wake up
  Wire.endTransmission(true);

  Serial.println("MPU-6050 siap!");
}

void loop() {
  // Baca 6 byte data accelerometer (ACCEL_XOUT_H sampai ACCEL_ZOUT_L)
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU_ADDR, 6, true);

  int16_t rawAx = Wire.read() << 8 | Wire.read();
  int16_t rawAy = Wire.read() << 8 | Wire.read();
  int16_t rawAz = Wire.read() << 8 | Wire.read();

  // Konversi ke satuan g (default skala ±2g = 16384 LSB/g)
  float ax = rawAx / 16384.0;
  float ay = rawAy / 16384.0;
  float az = rawAz / 16384.0;

  // Hitung Pitch dan Roll (derajat)
  float pitch = atan2(ay, sqrt(ax * ax + az * az)) * 180.0 / PI;
  float roll  = atan2(-ax, az) * 180.0 / PI;

  if (abs(pitch) > TILT_THRESHOLD || abs(roll) > TILT_THRESHOLD) {
    digitalWrite(BUZZER_PIN, HIGH);
  } else {
    digitalWrite(BUZZER_PIN, LOW);
  }

  Serial.print(pitch, 2);
  Serial.print(",");
  Serial.println(roll, 2);

  delay(200);
}
