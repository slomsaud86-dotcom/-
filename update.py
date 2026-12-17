import os, json, time, html, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

# (كلمة البحث، أقل سعر، أعلى سعر "صيدة" بالريال) عدلها حسب خبرتك بالسوق
WATCH = [
    ("ايربودز برو", 400, 700),
    ("قلاية هوائية", 150, 300),
    ("سماعة سوني", 500, 900),
    ("مكنسة لاسلكية", 300, 700),
    ("ماكينة قهوة", 250, 600),
    ("باور بانك انكر", 60, 150),
]

def post(url, body, headers={}):
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:400]}")

token = post("https://api.amazon.co.uk/auth/o2/token", {
    "grant_type": "client_credentials",
    "client_id": os.environ["CREDENTIAL_ID"],
    "client_secret": os.environ["CREDENTIAL_SECRET"],
    "scope": "creatorsapi::default"})["access_token"]

found, ok = {}, 0
for words, low, high in WATCH:
    time.sleep(1.5)
    try:
        res = post("https://creatorsapi.amazon/catalog/v1/searchItems", {
            "partnerTag": os.environ["PARTNER_TAG"], "keywords": words,
            "marketplace": "www.amazon.sa", "itemCount": 10,
            "resources": ["itemInfo.title", "offersV2.listings.price"]},
            {"Authorization": "Bearer " + token, "x-marketplace": "www.amazon.sa"})
        ok += 1
    except Exception as e:
        print(words, e)
        continue
    best = None
    for item in res.get("searchResult", {}).get("items", []):
        try:
            price = item["offersV2"]["listings"][0]["price"]["money"]["amount"]
            deal = (price / high, item["itemInfo"]["title"]["displayValue"],
                    price, item["detailPageURL"], item["asin"])
        except (KeyError, IndexError):
            continue
        if low <= price <= high and (not best or deal < best):
            best = deal
    if best:
        found[best[4]] = best

if not ok:
    raise SystemExit("كل الطلبات فشلت")

now = datetime.now(timezone(timedelta(hours=3)))
cards = "".join(
    f'<article><h2>{html.escape(title)}</h2><b>{price:,.2f} ر.س</b>'
    f'<a href="{html.escape(url)}" target="_blank" rel="sponsored noopener">شوفها في أمازون</a></article>'
    for _, title, price, url, _ in sorted(found.values())[:5])

page = f'''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>صيدات اليوم</title>
<style>:root{{color-scheme:light dark}}body{{font-family:system-ui,Tahoma;max-width:34rem;margin:auto;padding:1rem;line-height:1.6}}
h1{{border-bottom:6px solid #ffd23f}}h2{{font-size:1.05rem}}article{{border:1px solid #888;border-radius:12px;padding:1rem;margin:1rem 0}}
a{{display:block;background:#0b7a5c;color:#fff;text-align:center;padding:.6rem;border-radius:8px;text-decoration:none}}small{{display:block}}</style>
<h1>صيدات اليوم 🎯</h1>
<p>روابط عمولة: أكسب من المشتريات المؤهلة.<br>آخر تحديث: {now:%Y-%m-%d %H:%M} بتوقيت السعودية</p>
<main id="deals">{cards or "<p>ما فيه صيدات حالياً.</p>"}</main>
<small>الأسعار والتوفر دقيقة وقت التحديث المذكور وقابلة للتغيير. السعر الظاهر في Amazon.sa وقت الشراء هو المعتمد.</small>
<small dir="ltr">CERTAIN CONTENT THAT APPEARS ON THIS SITE COMES FROM AMAZON. THIS CONTENT IS PROVIDED 'AS IS' AND IS SUBJECT TO CHANGE OR REMOVAL AT ANY TIME.</small>
<small dir="ltr">As an Amazon Associate I earn from qualifying purchases.</small>
<script>if(Date.now()-{int(now.timestamp()*1000)}>864e5)document.getElementById("deals").textContent="الصيدات قيد التحديث."</script>
</html>'''
os.makedirs("site", exist_ok=True)
open("site/index.html", "w", encoding="utf-8").write(page)
print("صيدات:", min(len(found), 5))
