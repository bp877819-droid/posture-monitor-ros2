![Banner Proyek](header.png.jpeg)

# 🤖 Sistem Pemantauan Postur Tubuh Berbasis ROS2 & ESP32
**Tugas Mata Kuliah Robotika Medis**

## 👥 Tim Pengembang
| Nama Lengkap | NIM |
| :--- | :--- |
| Bintang Putra Gunawan | 123430028 |
| Aisyah Ratu Pratiwi | 123430106 |
| Gusti Ayu Tegar Ikhtiari Emily | 12343038 |

---

## 📌 Gambaran Umum
Proyek ini mengintegrasikan **ESP32** dan sensor inersia **MPU-6050** dengan framework **ROS2 Jazzy** untuk memantau orientasi tubuh serta memberikan peringatan dini risiko jatuh secara *real-time*.

Secara fungsional, sistem dibagi menjadi tiga lapisan utama:
- **Perangkat Keras (ESP32 + MPU-6050 + Buzzer):** Membaca data akselerometer sumbu X, Y, dan Z langsung melalui komunikasi I2C (`Wire.h`, alamat `0x68`), mengonversinya menjadi sudut *pitch* dan *roll*, serta membunyikan buzzer pada `GPIO 18` apabila kemiringan melewati batas aman `45°`.
- **Publisher Node (`mpu_publisher`):** Berjalan di Ubuntu (WSL2) untuk menangkap aliran data serial `pitch,roll` dari `/dev/ttyUSB0`, lalu mempublikasikannya ke topik `/patient_posture` bertipe `geometry_msgs/msg/Vector3`.
- **Subscriber Node (`posture_subscriber`):** Berlangganan ke topik `/patient_posture`, mengelompokkan nilai sudut ke dalam kategori postur pasien, dan menampilkannya secara langsung pada terminal.

Pemisahan antara akuisisi sensor dan pengolahan data lewat arsitektur *publisher–subscriber* ini membuat sistem lebih rapi, modular, dan mudah dikembangkan ke tahap selanjutnya (misalnya dashboard web atau pencatatan data pasien).

---

## 🧩 Arsitektur & Diagram Blok
Diagram berikut menggambarkan alur data dari pembacaan sensor hingga klasifikasi status postur di terminal ROS2 melalui jembatan USB ke WSL2:

![Diagram Blok Sistem](diagramblok.png.jpeg)

---

## 📊 Klasifikasi Status Postur
Nilai sudut `pitch` dan `roll` yang diterima oleh *subscriber* diterjemahkan menjadi enam kondisi berikut:

| Kondisi Sudut | Status yang Ditampilkan | Status Buzzer |
| :--- | :--- | :---: |
| `\|pitch\| > 45°` atau `\|roll\| > 45°` | PERINGATAN: KEMIRINGAN EKSTREM / RISIKO JATUH! | ON |
| `roll > 20°` | Miring ke Kanan | OFF |
| `roll < -20°` | Miring ke Kiri | OFF |
| `pitch > 20°` | Membungkuk / Miring Depan | OFF |
| `pitch < -20°` | Bersandar / Miring Belakang | OFF |
| `-20° ≤ pitch, roll ≤ 20°` | Postur Normal (Tegak/Stabil) | OFF |

---

## 📂 Struktur Repositori
```text
posture-monitor-ros2/
├── README.md
├── header.jpeg
├── diagramblok.jpeg
├── output.mp4
├── publisher_mpu.py
└── subscriber_posture.py
```

---

## 🛠️ Panduan Pembuatan & Menjalankan Sistem

### 1 — Daftar Komponen & Perangkat Lunak
| No | Komponen / Perangkat | Jumlah |
| :---: | :--- | :---: |
| 1 | ESP32 Dev Module | 1 |
| 2 | Sensor MPU-6050 (I2C) | 1 |
| 3 | Buzzer Aktif | 1 |
| 4 | Breadboard | 1 |
| 5 | Kabel jumper | Secukupnya |
| 6 | Kabel USB Data | 1 |
| 7 | PC Windows + Ubuntu (WSL2) + ROS2 Jazzy + `usbipd-win` | 1 |

### 2 — Pengkabelan MPU-6050 & Buzzer ke ESP32
| Komponen | Pin Komponen | Pin ESP32 |
| :--- | :---: | :---: |
| MPU-6050 | VCC | 3.3V / VIN |
| MPU-6050 | GND | GND |
| MPU-6050 | SDA | GPIO 21 |
| MPU-6050 | SCL | GPIO 22 |
| Buzzer Aktif | Positif (+) | GPIO 18 |
| Buzzer Aktif | Negatif (-) | GND |

### 3 — Firmware ESP32 (Arduino IDE)
Upload kode berikut ke ESP32. Sensor dibaca langsung melalui register I2C (`Wire.h`) agar lebih stabil tanpa bergantung pada validasi `WHO_AM_I` library eksternal.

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
```
> **Catatan:** Keluaran serial berupa format `pitch,roll` pada **115200 baud**. Setelah angka terbaca dengan benar di Serial Monitor, **tutup Serial Monitor** supaya port tidak terkunci.

### 4 — Menghubungkan USB ESP32 ke Ubuntu (WSL2)
Buka **PowerShell sebagai Administrator** di Windows untuk meneruskan perangkat USB ESP32 ke WSL2:
```powershell
usbipd list
usbipd bind --busid 1-1
usbipd attach --wsl --busid 1-1
```
*(Sesuaikan angka `--busid` dengan hasil `usbipd list` di komputer masing-masing).*

Selanjutnya, verifikasi port serial dan berikan izin akses di terminal **Ubuntu (WSL2)**:
```bash
ls /dev/ttyUSB* /dev/ttyACM*
sudo chmod 666 /dev/ttyUSB0
```

### 5 — Pembuatan Workspace & Package ROS2
Sebelum membangun workspace, panduan resmi penggunaan `colcon` pada ROS2 dapat dipelajari di:
- [Dokumentasi Resmi ROS2 — Colcon Tutorial](https://docs.ros.org/en/lyrical/ROS-Framework/client-libraries/Working-with-Client-Libraries/Colcon-Tutorial.html)

Siapkan workspace dan buat package `posture_monitor`:
```bash
source /opt/ros/jazzy/setup.bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
ros2 pkg create posture_monitor --build-type ament_python --dependencies rclpy geometry_msgs
```

### 6 — Kode Node Publisher & Subscriber
Tempatkan file `publisher_mpu.py` dan `subscriber_posture.py` di dalam folder `~/ros2_ws/src/posture_monitor/posture_monitor/`.

#### Publisher (`publisher_mpu.py`)
Membaca data `pitch,roll` dari `/dev/ttyUSB0` dan mengirimkannya ke topik `/patient_posture`:
```python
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
```

#### Subscriber (`subscriber_posture.py`)
Mendengarkan topik `/patient_posture` dan menampilkan status postur di terminal:
```python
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
```

### 7 — Instalasi Dependensi, Konfigurasi `setup.py`, & Build
Pasang `pyserial`:
```bash
sudo apt install -y python3-serial
```

Sesuaikan bagian `install_requires` dan `entry_points` pada `setup.py`:
```python
install_requires=['setuptools', 'pyserial'],
entry_points={
    'console_scripts': [
        'publisher_mpu = posture_monitor.publisher_mpu:main',
        'subscriber_posture = posture_monitor.subscriber_posture:main',
    ],
},
```

Lalu kompilasi package dengan `colcon`:
```bash
cd ~/ros2_ws
colcon build --packages-select posture_monitor
source install/setup.bash
```

### 8 — Menjalankan & Menguji Sistem
**Terminal 1 — Jalankan Publisher**
```bash
ros2 run posture_monitor publisher_mpu
```

**Terminal 2 — Jalankan Subscriber**
```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run posture_monitor subscriber_posture
```

**Terminal 3 (Opsional) — Cek Topik Secara Langsung**
```bash
ros2 topic list
ros2 topic echo /patient_posture
```

Untuk menghentikan node yang sedang berjalan, cukup tekan **`CTRL + C`** pada masing-masing terminal.

---

## 🎥 Demonstrasi Output Sistem
Rekaman berikut memperlihatkan proses kerja sistem secara langsung, meliputi:
- Pembacaan sudut *pitch* dan *roll* dari sensor MPU-6050
- Aktivasi buzzer di `GPIO 18` ketika sudut kemiringan melampaui `45°`
- Pengiriman data oleh node `mpu_publisher` ke topik `/patient_posture`
- Klasifikasi serta tampilan status postur secara *real-time* pada node `posture_subscriber`

▶️ **[Tonton Video Demonstrasi Sistem (https://drive.google.com/drive/folders/1zq1zghfA0DlJKg4QOG5pPGnVHmkQJGBy)](https://drive.google.com/drive/folders/1zq1zghfA0DlJKg4QOG5pPGnVHmkQJGBy)**

---

## 🚧 Kendala Umum & Penanganannya
1. **Sensor MPU-6050 Tidak Terbaca oleh Library `Adafruit_MPU6050`**
   - *Penyebab:* Validasi internal `mpu.begin()` menolak sensor meskipun pemindaian I2C pada alamat `0x68` merespons normal.
   - *Penanganan:* Komunikasi dilakukan langsung melalui register akselerometer (`0x3B`) dan register daya (`0x6B`) menggunakan `Wire.h`.

2. **Port Serial Terkunci & Tidak Terbaca di WSL2**
   - *Penyebab:* Serial Monitor Arduino IDE masih aktif sehingga menahan akses port USB, atau WSL2 belum diberi izin baca/tulis pada `/dev/ttyUSB0`.
   - *Penanganan:* Tutup Serial Monitor terlebih dahulu, jalankan `usbipd attach --wsl --busid 1-1` di PowerShell Administrator, lalu eksekusi `sudo chmod 666 /dev/ttyUSB0` di Ubuntu.

3. **Device USB Berubah Saat Kabel Dicabut-Pasang**
   - *Penyebab:* Nomor *busid* pada `usbipd` atau nama port (`/dev/ttyUSBx`) dapat berubah setelah kabel dilepas.
   - *Penanganan:* Periksa ulang dengan `usbipd list` di Windows dan `ls /dev/ttyUSB*` di Ubuntu sebelum menjalankan node publisher.

---

## 📚 Referensi
- [ROS2 Colcon Tutorial](https://docs.ros.org/en/lyrical/ROS-Framework/client-libraries/Working-with-Client-Libraries/Colcon-Tutorial.html)

## 💬 Diskusi & Masukan
Apabila ada pertanyaan, saran pengembangan, atau menemukan bug, silakan buat *issue* langsung pada repositori ini.

✨ **Terima kasih sudah berkunjung!** ✨
