from typing import Optional, Tuple

import rclpy
from rclpy.node import Node
import serial
from std_msgs.msg import String


def verify_checksum(sentence: str) -> bool:
    if "*" not in sentence:
        return True
    body, checksum_hex = sentence[1:].split("*", 1)
    checksum_hex = checksum_hex.strip()
    if not checksum_hex:
        return True
    calc = 0
    for ch in body:
        calc ^= ord(ch)
    try:
        return calc == int(checksum_hex, 16)
    except ValueError:
        return False


def nmea_coord_to_decimal(raw_val: str, hemisphere: str) -> Optional[Tuple[float, str]]:
    raw_val = raw_val.strip()
    hemisphere = hemisphere.strip().upper()
    if not raw_val or hemisphere not in {"N", "S", "E", "W"}:
        return None

    deg_len = 2 if hemisphere in {"N", "S"} else 3
    if len(raw_val) <= deg_len:
        return None

    try:
        degrees = float(raw_val[:deg_len])
        minutes = float(raw_val[deg_len:])
    except ValueError:
        return None

    if minutes < 0 or minutes >= 60:
        return None

    decimal_deg = degrees + minutes / 60.0
    if hemisphere in {"S", "W"}:
        decimal_deg = -abs(decimal_deg)
    else:
        decimal_deg = abs(decimal_deg)

    return decimal_deg, hemisphere


def parse_gpgga(line: str) -> Optional[str]:
    line = line.strip()
    if not line:
        return None

    if not line.startswith("$"):
        if line.startswith("GPGGA"):
            line = "$" + line
        else:
            return None

    if not verify_checksum(line):
        raise ValueError(f"Invalid NMEA checksum: {line}")

    clean_part = line.split("*", 1)[0]
    parts = [p.strip() for p in clean_part.split(",")]
    if parts[0].lstrip("$") != "GPGGA":
        return None

    if len(parts) < 8:
        raise ValueError(f"Incomplete $GPGGA sentence: {line}")

    lat_res = nmea_coord_to_decimal(parts[2], parts[3])
    lon_res = nmea_coord_to_decimal(parts[4], parts[5])
    if lat_res is None or lon_res is None:
        raise ValueError(f"Invalid coordinates in $GPGGA: {line}")

    lat_val, lat_hemi = lat_res
    lon_val, lon_hemi = lon_res

    try:
        satellites = int(parts[7])
        if satellites < 0:
            raise ValueError("Negative satellites count")
    except ValueError as exc:
        raise ValueError(f"Invalid satellites value in $GPGGA: {line}") from exc

    return (
        f"GPS: {abs(lat_val):.4f}° {lat_hemi}, "
        f"{abs(lon_val):.4f}° {lon_hemi} | Супутники: {satellites}"
    )


class GpsUartNode(Node):
    def __init__(self) -> None:
        super().__init__("gps_node")
        self.declare_parameter("port", "/dev/ttyUSB0")
        self.declare_parameter("baudrate", 9600)

        self.port: str = self.get_parameter("port").get_parameter_value().string_value
        self.baudrate: int = self.get_parameter("baudrate").get_parameter_value().integer_value

        self.publisher_ = self.create_publisher(String, "/gps_position", 10)
        self.ser: Optional[serial.Serial] = None

        self.get_logger().info(
            f"Starting gps_node on port={self.port}, baudrate={self.baudrate}"
        )
        self.timer = self.create_timer(0.1, self.read_serial_callback)

    def _ensure_serial(self) -> bool:
        if self.ser is not None and self.ser.is_open:
            return True
        try:
            self.ser = serial.Serial(port=self.port, baudrate=self.baudrate, timeout=0.05)
            self.get_logger().info(f"Connected to UART port {self.port}")
            return True
        except serial.SerialException as err:
            self.get_logger().warn(
                f"Cannot open UART port {self.port}: {err}",
                throttle_duration_sec=5.0,
            )
            return False

    def read_serial_callback(self) -> None:
        if not self._ensure_serial():
            return

        assert self.ser is not None
        try:
            raw_bytes = self.ser.readline()
            if not raw_bytes:
                return
            line = raw_bytes.decode("utf-8", errors="replace").strip()
            if not line:
                return
            parsed = parse_gpgga(line)
            if parsed:
                msg = String()
                msg.data = parsed
                self.publisher_.publish(msg)
                self.get_logger().info(f"Published: {msg.data}")
        except ValueError as err:
            self.get_logger().warn(f"Invalid NMEA data: {err}")
        except serial.SerialException as err:
            self.get_logger().error(f"UART read error: {err}")
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None

    def destroy_node(self) -> bool:
        if self.ser is not None and self.ser.is_open:
            self.ser.close()
        return super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = GpsUartNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
