import argparse
import io
import os
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import cv2
except ImportError:
    cv2 = None

from PIL import Image, ImageDraw


class FrameSource:
    def __init__(self, device: str = "/dev/video0", width: int = 640, height: int = 480):
        self.device = device
        self.width = width
        self.height = height
        self.cap = None
        self.frame_id = 0

        if cv2 is not None and os.path.exists(device):
            cap = cv2.VideoCapture(device)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                self.cap = cap

    def get_jpeg_frame(self) -> bytes:
        self.frame_id += 1
        if self.cap is not None:
            ok, frame = self.cap.read()
            if ok and frame is not None:
                ok_enc, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                if ok_enc:
                    return buf.tobytes()

        img = Image.new("RGB", (self.width, self.height), color=(24, 34, 48))
        draw = ImageDraw.Draw(img)
        x = (self.frame_id * 8) % max(1, self.width - 80)
        draw.rectangle([x, 180, x + 80, 260], fill=(0, 200, 140))
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        draw.text((20, 20), f"MJPEG Stream | Frame: {self.frame_id}", fill=(255, 255, 255))
        draw.text((20, 50), f"Time: {ts}", fill=(180, 220, 255))

        with io.BytesIO() as out:
            img.save(out, format="JPEG", quality=80)
            return out.getvalue()

    def close(self) -> None:
        if self.cap is not None:
            self.cap.release()


def make_handler(source: FrameSource, target_fps: float):
    frame_interval = 1.0 / max(1.0, target_fps)

    class MJPEGHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in ("/", "/index.html"):
                html = (
                    "<html><head><title>MJPEG Stream</title></head>"
                    "<body style='background:#111;color:#eee;font-family:sans-serif;'>"
                    "<h3>HTTP MJPEG Video Stream</h3>"
                    "<img src='/stream.mjpg' width='640' height='480'/>"
                    "</body></html>"
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return

            if self.path == "/stream.mjpg":
                self.send_response(200)
                self.send_header("Age", "0")
                self.send_header("Cache-Control", "no-cache, private")
                self.send_header("Pragma", "no-cache")
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=FRAME")
                self.end_headers()
                try:
                    while True:
                        t0 = time.monotonic()
                        jpg = source.get_jpeg_frame()
                        header = (
                            b"--FRAME\r\n"
                            b"Content-Type: image/jpeg\r\n"
                            + f"Content-Length: {len(jpg)}\r\n\r\n".encode("ascii")
                        )
                        self.wfile.write(header)
                        self.wfile.write(jpg)
                        self.wfile.write(b"\r\n")
                        self.wfile.flush()

                        elapsed = time.monotonic() - t0
                        sleep_time = frame_interval - elapsed
                        if sleep_time > 0:
                            time.sleep(sleep_time)
                except (BrokenPipeError, ConnectionResetError):
                    pass
                return

            self.send_error(404)

        def log_message(self, format, *args):
            return

    return MJPEGHandler


def main() -> None:
    parser = argparse.ArgumentParser(description="HTTP MJPEG video streaming server")
    parser.add_argument("--host", default="0.0.0.0", help="Server host")
    parser.add_argument("--port", type=int, default=8080, help="HTTP server port")
    parser.add_argument("--device", default="/dev/video0", help="Video device path")
    parser.add_argument("--fps", type=float, default=20.0, help="Target FPS (>= 15)")
    args = parser.parse_args()

    source = FrameSource(device=args.device)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(source, args.fps))
    print(f"MJPEG server running at http://localhost:{args.port} (FPS: {args.fps})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        source.close()


if __name__ == "__main__":
    main()
