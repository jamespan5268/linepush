import requests, re, os, random, datetime
from bs4 import BeautifulSoup
from pathlib import Path
from flask import Flask
from opencc import OpenCC
import cloudinary
import cloudinary.uploader

app = Flask(__name__)

# =========[ 使用者設定區 ]=========
cloudinary.config(
    cloud_name="dkiggmmuk",
    api_key="218587589726551",
    api_secret="dAU_fPF6d0mm5d14_-1u-vqBptA"
)

CHANNEL_ACCESS_TOKEN = "Ag0RQgh92gLb0shB4NSncDyUol/HUIvDThofPFaK9gNpx1qbk2c2st56W12s1rXS2Fh/7XZLGmR+JDO6rZccgjGlwHfiJqJiTPLowA94sNVAoqwMhJWyjPjIEj8uj7PHUA4O5i7KhI/IAkhyaWzF5AdB04t89/1O/w1cDnyilFU="
USER_ID = "Uf51ffd305ce026921198cca620f8b554"
# =================================

@app.route('/')
def home():
    return "✅ LINE 早安推播服務已啟動！前往 /push 觸發手動推播。"

@app.route('/push')
def push_message():
    try:
        # ---- (1) 取得每日早安句 ----
        url = 'https://blissbies.com/blog/good-morning-greetings-zh/'
        html = requests.get(url)
        bs = BeautifulSoup(html.text, 'lxml')
        content = bs.select('h2.wp-block-heading~p~ol>li')
        content_txt = [x.text.strip() for x in content if x.text.strip()]

        # ---- (2) 簡體轉繁體 ----
        cc = OpenCC('s2t')
        phrases = [cc.convert(x) for x in content_txt]

        # ---- (3) 產生當日訊息 ----
        now = datetime.datetime.now()
        today = now.strftime("%Y/%m/%d")
        message_text = random.choice(phrases) + "\n" + f"🌞 早安！今天是 {today}"

        # ---- (4) 取得圖片 ----
        url = "https://sticker.fpg.com.tw/sticker.aspx?sticker_id=200000602"
        res = requests.get(url)
        soup = BeautifulSoup(res.text, 'lxml')
        img_list = soup.find_all('img')
        pattern = re.compile(r'.+\.jpg$', re.IGNORECASE)
        img_set = set()

        for x in img_list:
            src = x.get('data-original', '')
            if pattern.match(src):
                if not src.startswith('http'):
                    src = 'https://sticker.fpg.com.tw/' + src
                img_set.add(src)

        img_list_final = sorted(list(img_set))[:20]

        # 建立資料夾
        dir_name = 'data'
        os.makedirs(dir_name, exist_ok=True)

        for i, x in enumerate(img_list_final):
            content = requests.get(x).content
            file_name = f'{dir_name}/img{i}.jpg'
            with open(file_name, 'wb') as fwb:
                fwb.write(content)

        image_files = list(Path("data/").glob("*.jpg"))
        if not image_files:
            return "找不到圖片", 500

        selected_image = random.choice(image_files)

        # ---- (5) 上傳到 Cloudinary ----
        result = cloudinary.uploader.upload(str(selected_image))
        cloud_url = result["secure_url"]

        # ---- (6) 傳送 LINE 推播 ----
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {CHANNEL_ACCESS_TOKEN}"
        }
        payload = {
            "to": USER_ID,
            "messages": [
                {"type": "text", "text": message_text},
                {
                    "type": "image",
                    "originalContentUrl": cloud_url,
                    "previewImageUrl": cloud_url
                }
            ]
        }
        res = requests.post("https://api.line.me/v2/bot/message/push",
                            headers=headers, json=payload)
        if res.status_code == 200:
            return f"✅ 成功推播：{message_text}"
        else:
            return f"❌ LINE 傳送失敗：{res.text}", 500

    except Exception as e:
        return f"❌ 發生錯誤：{e}", 500

if __name__ == "__main__":
    app.run()
