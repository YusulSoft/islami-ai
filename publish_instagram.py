#!/usr/bin/env python3
"""Instagram'a Reel paylaşır (Instagram API with Instagram Login, graph.instagram.com).
Kullanım: python publish_instagram.py <video_url> <aciklama_dosyasi>
Gerekli ortam değişkeni: INSTAGRAM_ACCESS_TOKEN. İsteğe bağlı: INSTAGRAM_USER_ID (yoksa "me"),
AI_ETIKETI=true|false (varsayılan true: 'yapay zekâ ile üretildi' bildirimi)."""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error

TOKEN = os.environ["INSTAGRAM_ACCESS_TOKEN"]
UID = os.environ.get("INSTAGRAM_USER_ID") or "me"
# INSTAGRAM_USER_ID varsa: sistem kullanıcısı token'ı (Unified login) -> graph.facebook.com, yoksa Instagram Login -> graph.instagram.com
SUAT = UID != "me"
API = "https://graph.facebook.com/v21.0" if SUAT else "https://graph.instagram.com/v21.0"

def call(method, path, params):
    params = dict(params, access_token=TOKEN)
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    req = urllib.request.Request(url if method == "POST" else url + "?" + data.decode(),
                                 data=data if method == "POST" else None, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram API hatası {e.code}: {e.read().decode()[:500]}")

def refresh_token():
    """Token'ı yenile (60 günlük süre uzar). Değeri değişirse uyarı verir."""
    url = ("https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token="
           + urllib.parse.quote(TOKEN))
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            new = json.load(r)
        if new.get("access_token") and new["access_token"] != TOKEN:
            print("UYARI: Token değişti, GitHub secret'ını güncelle.")
        print("Token yenilendi, kalan süre (sn):", new.get("expires_in"))
    except Exception as e:                       # yenileme başarısız olsa da paylaşım denenir
        print("Token yenilenemedi:", e)

def main():
    video_url, caption_file = sys.argv[1], sys.argv[2]
    caption = open(caption_file, encoding="utf-8").read().strip()
    if not SUAT:
        refresh_token()      # sistem kullanıcısı token'ı süresizdir, yenileme gerekmez
    p = {"media_type": "REELS", "video_url": video_url, "caption": caption, "share_to_feed": "true"}
    if os.environ.get("AI_ETIKETI", "true").lower() == "true":
        p["is_ai_generated"] = "true"
    cid = call("POST", f"{UID}/media", p)["id"]
    for _ in range(40):                          # en fazla ~6 dk bekle
        st = call("GET", cid, {"fields": "status_code"}).get("status_code")
        print("durum:", st)
        if st == "FINISHED": break
        if st in ("ERROR", "EXPIRED"): sys.exit("Konteyner işlenemedi: " + st)
        time.sleep(10)
    else:
        sys.exit("Zaman aşımı: video işlenmedi.")
    print("Paylaşıldı, medya id:", call("POST", f"{UID}/media_publish", {"creation_id": cid})["id"])

if __name__ == "__main__":
    main()
