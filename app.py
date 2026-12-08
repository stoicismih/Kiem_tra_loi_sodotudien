"""Soát sơ đồ điện: app chạy trên máy. DWG được đổi sang DXF bằng ODA File Converter."""
import glob, os, shutil, subprocess, sys, tempfile, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8765
HOST = f"127.0.0.1:{PORT}"
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def find_oda():
    if os.environ.get("ODA_PATH"):
        return os.environ["ODA_PATH"]
    found = []
    for var in ("ProgramFiles", "ProgramFiles(x86)"):
        root = os.environ.get(var)
        if root:
            found += glob.glob(os.path.join(root, "ODA", "*", "ODAFileConverter.exe"))
    return sorted(found)[-1] if found else None


def dwg_to_dxf(data):
    oda = find_oda()
    if not oda:
        raise RuntimeError("Chưa thấy ODA File Converter. Hãy cài nó rồi thử lại.")
    with tempfile.TemporaryDirectory() as tmp:
        src, out = os.path.join(tmp, "in"), os.path.join(tmp, "out")
        os.mkdir(src)
        os.mkdir(out)
        with open(os.path.join(src, "input.dwg"), "wb") as f:
            f.write(data)
        # thư mục vào, thư mục ra, phiên bản, kiểu, quét thư mục con, audit, bộ lọc
        subprocess.run([oda, src, out, "ACAD2018", "DXF", "0", "1", "*.DWG"], timeout=300)
        result = os.path.join(out, "input.dxf")
        if not os.path.exists(result):
            raise RuntimeError("ODA không chuyển được file DWG này.")
        with open(result, "rb") as f:
            return f.read()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body, kind):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != HOST or self.path != "/":
            return self.reply(404, b"", "text/plain")
        with open(os.path.join(BASE, "index.html"), "rb") as f:
            self.reply(200, f.read(), "text/html; charset=utf-8")

    def do_POST(self):
        # Header riêng: trang web khác không gửi được yêu cầu này tới app
        if self.headers.get("Host") != HOST or self.path != "/dwg" or self.headers.get("X-App") != "1":
            return self.reply(403, b"", "text/plain")
        data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            self.reply(200, dwg_to_dxf(data), "application/octet-stream")
        except Exception as e:
            self.reply(500, str(e).encode("utf-8"), "text/plain; charset=utf-8")


def open_window():
    url = f"http://{HOST}/"
    edge = shutil.which("msedge")
    for var in ("ProgramFiles(x86)", "ProgramFiles"):
        p = os.path.join(os.environ.get(var, ""), "Microsoft", "Edge", "Application", "msedge.exe")
        if not edge and os.path.isfile(p):
            edge = p
    if edge:
        subprocess.Popen([edge, f"--app={url}"])
    else:
        webbrowser.open(url)


if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        open_window()          # app đang chạy sẵn
        sys.exit()
    if "--no-window" not in sys.argv:
        threading.Timer(0.5, open_window).start()
    print("App đang chạy. Đóng cửa sổ đen này để thoát.")
    server.serve_forever()
