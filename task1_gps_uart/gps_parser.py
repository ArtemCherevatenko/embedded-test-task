import argparse
import sys
import time
from typing import Optional, Tuple

import serial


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


def run_serial_reader(port: str, baudrate: int, timeout: float = 1.0) -> None:
    while True:
        try:
            with serial.Serial(port=port, baudrate=baudrate, timeout=timeout) as ser:
                print(f"Connected to {port} ({baudrate} baud)", flush=True)
                while True:
                    try:
                        raw_bytes = ser.readline()
                        if not raw_bytes:
                            continue
                        line = raw_bytes.decode("utf-8", errors="replace").strip()
                        if not line:
                            continue
                        formatted = parse_gpgga(line)
                        if formatted:
                            print(formatted, flush=True)
                    except ValueError as err:
                        print(f"[Data error] {err}", file=sys.stderr, flush=True)
                    except serial.SerialException as err:
                        print(f"[Port read error] {err}", file=sys.stderr, flush=True)
                        break
        except serial.SerialException as err:
            print(f"[Port open error {port}] {err}", file=sys.stderr, flush=True)
            time.sleep(2.0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Read GPS NMEA $GPGGA from UART")
    parser.add_argument("--port", default="/dev/ttyUSB0", help="UART port path")
    parser.add_argument("--baudrate", type=int, default=9600, help="Baud rate")
    parser.add_argument(
        "--test-sample",
        action="store_true",
        help="Verify parser on a sample NMEA string without hardware UART",
    )
    args = parser.parse_args()

    if args.test_sample:
        sample = "$GPGGA,123519.487,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*42"
        print(parse_gpgga(sample))
        return

    run_serial_reader(port=args.port, baudrate=args.baudrate)


if __name__ == "__main__":
    main()
