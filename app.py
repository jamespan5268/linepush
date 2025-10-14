import requests,re,os
from bs4 import BeautifulSoup
from pathlib import Path
import random
import datetime
from opencc import OpenCC
import cloudinary
import cloudinary.uploader

# =========[ 使用者設定區 ]=========
#  Cloudinary 設定（到 https://cloudinary.com 註冊後，從 Dashboard 取得以下資訊）
cloudinary.config(
    cloud_name="dkiggmmuk",
    api_key="218587589726551",
    api_secret="dAU_fPF6d0mm5d14_-1u-vqBptA"
)
#
# #  LINE Messaging API 設定
CHANNEL_ACCESS_TOKEN = "Ag0RQgh92gLb0shB4NSncDyUol/HUIvDThofPFaK9gNpx1qbk2c2st56W12s1rXS2Fh/7XZLGmR+JDO6rZccgjGlwHfiJqJiTPLowA94sNVAoqwMhJWyjPjIEj8uj7PHUA4O5i7KhI/IAkhyaWzF5AdB04t89/1O/w1cDnyilFU="
USER_ID = "Uf51ffd305ce026921198cca620f8b554"
# # =================================


# ---- (1) 取得每日早安句 ----
url = 'https://blissbies.com/blog/good-morning-greetings-zh/'
html = requests.get(url)
bs = BeautifulSoup(html.text, 'lxml')
content = bs.select('h2.wp-block-heading~p~ol>li')
print(content)
content_txt = [x.text.strip() for x in content if x.text.strip()]
print(content_txt)

# ---- (2) 簡體轉繁體 ----
cc = OpenCC('s2t')
phrases = [cc.convert(x) for x in content_txt]

#
# # ---- (3) 產生當日訊息 ----
now = datetime.datetime.now()
today = now.strftime("%Y/%m/%d")
message_text = random.choice(phrases) + "\n" + f"🌞 早安！今天是 {today}"
# #-----下載圖片--begin
#
url="https://sticker.fpg.com.tw/sticker.aspx?sticker_id=200000602"
res=requests.get(url)
soup=BeautifulSoup(res.text,'lxml')
img_list=soup.find_all('img')
# print(img_list)
pattern=re.compile(r'.+\.jpg$',re.IGNORECASE)
img_set = set()

for x in img_list:
    src = x.get('data-original', '')
    if pattern.match(src):
        # 如果不是 http 開頭，就補上完整網址
        if not src.startswith('http'):
            src = 'https://sticker.fpg.com.tw/' + src
        img_set.add(src)
img_list_final=sorted(list(img_set))
img_list_final=img_list_final[:20]
print(f"共找到 {len(img_set)} 張圖片，準備下載前 20 張。")
# #
for x in img_list_final:
    print(x)
dir_name='data'
if not os.path.exists(dir_name):
    os.mkdir(dir_name)
for i,x in enumerate(img_list_final):
    content=requests.get(x).content
    file_name = f'{dir_name}/img{i}.jpg'
    with open(file_name,'wb') as fwb:
        fwb.write(content)
print(f"共下載 {len(img_list_final)} 張圖片")
# #-----下載圖片--end
#
# # # ---- (4) 隨機選一張本地圖片 ----
image_files = list(Path("data/").glob("*.jpg"))
if not image_files:
    raise FileNotFoundError(" 沒有找到 data/ 資料夾中的 JPG 圖片。請放入至少一張。")

selected_image = random.choice(image_files)
print(f"選中的圖片: {selected_image.name}")
# #
# # # ---- (5) 上傳圖片到 Cloudinary ----
def upload_to_cloudinary(image_path):
    try:
        result = cloudinary.uploader.upload(str(image_path))
        img_url = result["secure_url"]
        print(f"圖片上傳成功：{img_url}")
        return img_url
    except Exception as e:
        raise Exception(f" Cloudinary 上傳失敗: {e}")

print("上傳圖片到 Cloudinary 中...")
cloud_url = upload_to_cloudinary(selected_image)
#
# # # ---- (6) 發送到 LINE Messaging API ----
headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {CHANNEL_ACCESS_TOKEN}"
}

payload = {
    "to": USER_ID,
    "messages": [
        {
            "type": "text",
            "text": message_text
        },
        {
            "type": "image",
            "originalContentUrl": cloud_url,
            "previewImageUrl": cloud_url
        }
    ]
}

print("傳送訊息到 LINE...")
res = requests.post("https://api.line.me/v2/bot/message/push", headers=headers, json=payload)
print("LINE 傳送結果:", res.status_code, res.text)

if res.status_code == 200:
    print("早安訊息推播成功！")
else:
    print("傳送失敗，請檢查 Token 或 User ID 是否正確。")
