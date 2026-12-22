"""Opt-in macOS interface binding scoped to Qwen requests."""
import socket
import sys
import ipaddress
import httpx
from httpcore._backends.sync import SyncStream, SyncBackend

HOST = "cn-beijing.maas.qianwenaiapi.com"


def direct_client(interface):
    if sys.platform != "darwin":
        raise ValueError("此选项仅支持 macOS")
    index = socket.if_nametoindex(interface)
    addresses = {"dns.alidns.com":["223.6.6.6","223.5.5.5"]}

    class Bound(SyncBackend):
        def connect_tcp(self,host,port,timeout=None,**kwargs):
            if host not in addresses or port != 443:
                raise ValueError("未授权的地址")
            for ip in addresses[host]:
                sock = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
                try:
                    sock.settimeout(min(timeout or 8,8))
                    sock.setsockopt(socket.IPPROTO_IP,25,index)  # macOS IP_BOUND_IF
                    sock.connect((ip,port))
                    return SyncStream(sock)
                except OSError:
                    sock.close()
            raise ConnectionError("直连失败")

    def client(timeout):
        transport = httpx.HTTPTransport(trust_env=False)
        transport._pool._network_backend = Bound()
        return httpx.Client(transport=transport,trust_env=False,timeout=timeout)

    with client(10) as dns:
        res = dns.get("https://dns.alidns.com/resolve",params={"name":HOST,"type":"A"})
        res.raise_for_status()
        addresses[HOST] = [a["data"] for a in res.json()["Answer"] if a["type"]==1 and ipaddress.IPv4Address(a["data"]).is_global]
    del addresses["dns.alidns.com"]
    return client(120)
