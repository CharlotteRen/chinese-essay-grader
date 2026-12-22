"""固定本地地址，确保每次打开时访问同一个浏览器存储空间。"""
import webbrowser
from threading import Thread
from time import sleep

import uvicorn


def open_when_ready(server):
    while not server.started:
        sleep(0.2)
    webbrowser.open("http://127.0.0.1:8765")


if __name__ == "__main__":
    service = uvicorn.Server(uvicorn.Config("backend.main:app", host="127.0.0.1", port=8765))
    Thread(target=open_when_ready, args=(service,), daemon=True).start()
    service.run()
