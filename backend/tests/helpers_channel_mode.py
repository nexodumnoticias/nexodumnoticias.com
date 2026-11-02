# Helper: toggle channel mode for manual UI checks. usage: python helpers_channel_mode.py on <mode>|off
import sys
import requests
from test_security_playout import API, ADMIN, login, put_settings, hb

a = login(ADMIN)
if sys.argv[1] == "on":
    t = requests.post(f"{API}/admin/tv/playout/token", headers=a).json()["token"]
    put_settings(a, playout_enabled=True, youtube_channel_id="UCtest123")
    print(hb(t, mode=sys.argv[2] if len(sys.argv) > 2 else "recorded").status_code)
    print(requests.get(f"{API}/tv/now").json())
else:
    put_settings(a, playout_enabled=False, youtube_channel_id="")
    print(requests.get(f"{API}/tv/now").json().get("channel"))
