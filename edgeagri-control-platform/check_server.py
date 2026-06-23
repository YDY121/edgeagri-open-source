import urllib.request


with urllib.request.urlopen("http://127.0.0.1:8090", timeout=5) as resp:
    print(resp.status)
