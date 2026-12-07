# Embedded Test Task

Репозиторій містить рішення трьох практичних задач:
- `task1_gps_uart/gps_parser.py` — зчитування NMEA `$GPGGA` з UART-порту та вивід координат і кількості супутників;
- `task2_video_stream/mjpeg_server.py` — HTTP MJPEG відеострімінг (Варіант C);
- `task3_ros2_gps` — ROS2-нода `gps_node` для зчитування GPS з UART та публікації у топік `/gps_position`.

## Інструкції запуску

### Завдання 1. UART + Парсинг GPS
- Встановлення залежності: `pip3 install pyserial`
- Запуск скрипта: `python3 task1_gps_uart/gps_parser.py --port /dev/ttyUSB0 --baudrate 9600`
- Перевірка парсингу на тестовому NMEA-рядку без фізичного UART: `python3 task1_gps_uart/gps_parser.py --test-sample`

### Завдання 2. Стрімінг відео (HTTP MJPEG)
- Встановлення залежності: `pip3 install pillow`
- Запуск сервера: `python3 task2_video_stream/mjpeg_server.py --host 0.0.0.0 --port 8080 --fps 20`
- Перевірка у браузері: `http://localhost:8080`

### Завдання 3. ROS2-нода з UART
- Збірка пакета: `colcon build --packages-select gps_uart_node`
- Активація середовища: `source install/setup.bash`
- Запуск ноди: `ros2 run gps_uart_node gps_node --ros-args -p port:=/dev/ttyUSB0`
- Перевірка топіка: `ros2 topic echo /gps_position`
