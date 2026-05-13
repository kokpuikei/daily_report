import requests
import time

BASE_URL = "http://127.0.0.1:8001"

ACCESS_KEY = "WK_5IS64cWiI8jfLjnkjsx02uubDtPa8rm"
SECRET_KEY = "SKAhSv1ksDiYDwONWiGz1puvUgtUWGDXvb"

HEADERS = {
    "Authorization": f"AK-SK {ACCESS_KEY}:{SECRET_KEY}"
}

MP_IDS = [
    "MP_WXS_1791575621",
    "MP_WXS_3096382710",
    "MP_WXS_3277521174",
    "MP_WXS_3932645244",
    "MP_WXS_3270332840",
    "MP_WXS_3519073339",
    "MP_WXS_3577389258",
    "MP_WXS_3898221321",
    "MP_WXS_3587489630",
    "MP_WXS_3881524286",
    "MP_WXS_3900464567",
    "MP_WXS_3234603397",
    "MP_WXS_3098664225"
]

for mp_id in MP_IDS:
    url = f"{BASE_URL}/api/v1/wx/mps/update/{mp_id}?start_page=0&end_page=1"

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=60
        )

        print(f"{mp_id}: {response.status_code}")

        if response.status_code != 200:
            print(response.text)

    except Exception as e:
        print(f"{mp_id}: {e}")

    time.sleep(3)

print("全部公众号刷新完成")