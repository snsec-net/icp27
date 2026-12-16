import time
from urllib.request import urlopen

for name in ["python.org", "pypi.org"]:
    res = urlopen("https://" + name)
    print(name, res.status, len(res.read()))
    time.sleep(1)
print("요청 완료")
