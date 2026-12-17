![Header](header.png)

# 🤖 ROS2 + ESP32 Posture Monitoring System
**Project MK Robotika Medis**

## 👥 Anggota Kelompok
| Nama | NIM |
| :--- | :--- |
| Bintang Putra Gunawan | 123430028 |
| Aisyah Ratu Pratiwi | 123430106 |
| Gusti Ayu Tegar Ikhtiari Emily | 12343038 |

## 📌 Pendahuluan
Sistem ini merupakan implementasi **ROS2 Jazzy** dengan integrasi **ESP32** dan sensor inersia **MPU-6050** sebagai perangkat *embedded* untuk memantau postur tubuh serta mendeteksi risiko jatuh secara *real-time*, yang disusun untuk memenuhi tugas mata kuliah **Robotika Medis**.

Dalam project ini:
- **ESP32** berperan membaca data akselerometer dari sensor **MPU-6050** melalui komunikasi I2C (`Wire.h`, alamat `0x68`), menghitung sudut *pitch* dan *roll*, serta mengaktifkan **buzzer** (`GPIO 18`) apabila kemiringan melebihi ambang batas `45°`.
- **Node Publisher (`mpu_publisher`)** pada Ubuntu (WSL) bertugas membaca data serial `pitch,roll` dari ESP32 melalui port `/dev/ttyUSB0` dan mem-publish data ke topic `/patient_posture` (`geometry_msgs/msg/Vector3`).
- **Node Subscriber (`posture_subscriber`)** menerima data dari topic `/patient_posture`, mengklasifikasikan kondisi postur ke dalam 6 kategori, dan menampilkannya secara *real-time* di terminal.

Arsitektur 2-node *publisher–subscriber* ini memisahkan proses akuisisi data perangkat keras dari logika pemantauan sehingga sistem lebih modular dan mudah dikembangkan.

## 🧩 Diagram Blok Sistem
Diagram blok berikut menunjukkan arsitektur sistem **ROS2 + ESP32 Posture Monitoring System**, mulai dari sensor, mikrokontroler, jembatan USB ke WSL, hingga komunikasi dua node pada ROS2.

![Diagram Blok Sistem](diagramblok.jpg)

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
**Koneksi Pin**
| Komponen | Pin Komponen | Pin ESP32 |
| :--- | :---: | :---: |
| MPU-6050 | VCC | 3.3V / VIN |
| MPU-6050 | GND | GND |
| MPU-6050 | SDA | GPIO 21 |
| MPU-6050 | SCL | GPIO 22 |
| Buzzer Aktif | Positif (+) | GPIO 18 |
| Buzzer Aktif | Negatif (-) | GND |

**Program ESP32 (Arduino IDE)**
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

OUTPUT: angka pitch,roll dalam derajat via port serial (115200 baud). Setelah terverifikasi, tutup Serial Monitor agar port tidak terkunci.

### 3 — Persiapan Koneksi USB ke Ubuntu (WSL)
Jalankan di PowerShell Administrator (Windows) untuk meneruskan ESP32 ke WSL:
usbipd list
usbipd bind --busid 1-1
usbipd attach --wsl --busid 1-1

Lalu di Terminal Ubuntu (WSL), cek port dan berikan izin akses:
ls /dev/ttyUSB* /dev/ttyACM*
sudo chmod 666 /dev/ttyUSB0

### 4 — Membuat Package ROS2
source /opt/ros/jazzy/setup.bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
ros2 pkg create posture_monitor --build-type ament_python --dependencies rclpy geometry_msgs

Struktur direktori otomatis terbentuk:
posture_monitor/
  ├── package.xml
  ├── setup.py
  └── posture_monitor/
       └── __init__.py

### 5 — Pembuatan Publisher dan Subscriber
Publisher: publisher_mpu.py

Membaca data serial pitch,roll dari /dev/ttyUSB0 (ESP32) → mem-publish ke topic ROS2 /patient_posture.
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Vector3
import serial

class MpuPublisher(Node):
    def __init__(self):
        super().__init__('mpu_publisher')
        self.publisher_ = self.create_publisher(Vector3, 'patient_posture', 10)
        self.serial_port = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)
        self.timer = self.create_timer(0.2, self.publish_data)

    def publish_data(self):
        if self.serial_port.in_waiting > 0:
            try:
                line = self.serial_port.readline().decode('utf-8').strip()
                parts = line.split(',')
                if len(parts) == 2:
                    msg = Vector3()
                    msg.x = float(parts[0])
                    msg.y = float(parts[1])
                    msg.z = 0.0
                    self.publisher_.publish(msg)
                    self.get_logger().info(f'Publishing -> Pitch: {msg.x:.1f}° | Roll: {msg.y:.1f}°')
            except ValueError:
                pass

def main(args=None):
    rclpy.init(args=args)
    node = MpuPublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

Subscriber: subscriber_posture.py

Menerima data pitch dan roll, mengklasifikasikan status postur, dan menampilkannya di terminal.
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Vector3

class PostureSubscriber(Node):
    def __init__(self):
        super().__init__('posture_subscriber')
        self.subscription = self.create_subscription(
            Vector3,
            'patient_posture',
            self.listener_callback,
            10)

    def listener_callback(self, msg):
        pitch = msg.x
        roll = msg.y

        if abs(roll) > 45.0 or abs(pitch) > 45.0:
            status = "PERINGATAN: KEMIRINGAN EKSTREM / RISIKO JATUH! (Buzzer ON)"
        elif roll > 20.0:
            status = "Miring ke Kanan"
        elif roll < -20.0:
            status = "Miring ke Kiri"
        elif pitch > 20.0:
            status = "Membungkuk / Miring Depan"
        elif pitch < -20.0:
            status = "Bersandar / Miring Belakang"
        else:
            status = "Postur Normal (Tegak/Stabil)"

        self.get_logger().info(f'[Pitch: {pitch:5.1f}° | Roll: {roll:5.1f}°] -> Status: {status}')

def main(args=None):
    rclpy.init(args=args)
    node = PostureSubscriber()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

Note: Simpan kedua file di dalam folder posture_monitor/posture_monitor/:
posture_monitor/
  ├── package.xml
  ├── setup.py
  └── posture_monitor/
       ├── __init__.py
       ├── publisher_mpu.py
       └── subscriber_posture.py

### 6 — Instalasi Dependency & Konfigurasi setup.py
Install pyserial:
sudo apt install -y python3-serial

Tambahkan 'pyserial' ke install_requires dan daftarkan kedua entry point di setup.py:
install_requires=['setuptools', 'pyserial'],
entry_points={
    'console_scripts': [
        'publisher_mpu = posture_monitor.publisher_mpu:main',
        'subscriber_posture = posture_monitor.subscriber_posture:main',
    ],
},

### 7 — Build Workspace ROS2
cd ~/ros2_ws
colcon build --packages-select posture_monitor
source install/setup.bash

### 8 — Menjalankan Node
Menjalankan Publisher (Terminal 1)
ros2 run posture_monitor publisher_mpu

Menjalankan Subscriber (Terminal 2 baru)
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run posture_monitor subscriber_posture

Note: Lakukan berurutan. Terminal 2 akan menampilkan sudut Pitch, Roll, dan klasifikasi status postur secara real-time.

### 9 — Menghentikan Node
Tekan CTRL + C pada masing-masing terminal.

Menutup terminal akan otomatis menghentikan node yang sedang berjalan.

🎥 OUTPUT & VIDEO DEMONSTRASI SISTEM
Video berikut menampilkan output sistem secara real-time, yang mencakup:

Pembacaan sudut pitch dan roll oleh sensor MPU-6050

Pengaktifan buzzer saat kemiringan melewati 45°

Publisher ROS2 yang mem-publish data ke topic /patient_posture

Subscriber ROS2 yang menampilkan klasifikasi status postur di terminal

▶️ Video Output Sistem

Klik di sini untuk melihat video output sistem
