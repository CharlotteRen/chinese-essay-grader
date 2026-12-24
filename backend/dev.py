"""开发时仅重启后端进程，避免 Windows 下重载信号同时停止 Vite。"""
import subprocess
import sys
from pathlib import Path
from time import sleep


def snapshot():
    # 项目业务代码位于根目录和 backend，跳过虚拟环境和前端依赖。
    files = [*Path.cwd().glob("*.py"), *Path("backend").rglob("*.py")]
    return {p: p.stat().st_mtime_ns for p in files if p.is_file()}


if __name__ == "__main__":
    command = [
        sys.executable, "-X", "utf8", "-m", "uvicorn", "backend.main:app",
        "--host", "127.0.0.1", "--port", "8766",
    ]
    while True:
        previous = snapshot()
        with subprocess.Popen(command) as server:
            try:
                while server.poll() is None:
                    sleep(0.5)
                    if snapshot() != previous:
                        print("检测到 Python 文件变化，正在重启后端", flush=True)
                        break
                else:
                    sys.exit(server.returncode)
            finally:
                if server.poll() is None:
                    server.terminate()
