import os
import json
import requests
import gspread
import time
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime, timedelta, timezone
from google import genai


print("========== JOB START ==========")


# -----------------------------
# API再試行関数
# -----------------------------

def fetch_json_with_retry(url, retries=3, timeout=10):

    for i in range(retries):
        try:
            response = requests.get(url, timeout=timeout)
            response.raise_for_status()
            return response.json()

        except Exception as e:
            print(f"API失敗 {i+1}/{retries} : {e}")
            time.sleep(2)

    return None

# -----------------------------
# バックアップ翻訳（LibreTranslate）
# -----------------------------

def backup_translate(text):

    try:

        url = "https://api.mymemory.translated.net/get"

        params = {
            "q": text,
            "langpair": "en|ja"
        }

        res = requests.get(url, params=params, timeout=10)

        if res.status_code == 200:

            data = res.json()

            if "responseData" in data:
                return data["responseData"]["translatedText"]

    except Exception as e:
        print(f"::warning::バックアップ翻訳失敗 {e}")

    return None
# -----------------------------
# Google Sheets 接続
# -----------------------------
scope = [
'https://spreadsheets.google.com/feeds',
'https://www.googleapis.com/auth/drive'
]

creds_dict = json.loads(os.environ['GCP_CREDENTIALS'])
creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)

client = gspread.authorize(creds)

SHEET_ID = "1NUwv46PPjc8r-o9VGwMxcpNsdVaibSNXMRJ2yXveZsM"
spreadsheet = client.open_by_key(SHEET_ID)

# -----------------------------
# 翻訳キャッシュ確認
# -----------------------------
def get_cached_translation(sheet, english_text):

    try:
        english_column = sheet.col_values(3)

        for i, text in enumerate(english_column):
            if text == english_text:
                return sheet.cell(i+1,2).value

    except Exception as e:
        print(f"::warning::キャッシュ確認失敗 {e}")

    return None

# -----------------------------
# 今日の日付（日本時間）
# -----------------------------

jst = timezone(timedelta(hours=9))
today = datetime.now(jst).strftime('%Y/%m/%d %H:%M')


# -----------------------------
# 為替レート取得
# -----------------------------

usd_rate = "取得失敗"
eur_rate = "取得失敗"

ex_url = "https://open.er-api.com/v6/latest/JPY"

ex_data = fetch_json_with_retry(ex_url)

if ex_data:

    try:
        usd_rate = f"{1 / ex_data['rates']['USD']:.2f}円"
        eur_rate = f"{1 / ex_data['rates']['EUR']:.2f}円"

        print("::notice::為替データ取得成功")

    except Exception as e:
        print(f"::warning::為替データ解析失敗 {e}")

else:
    print("::warning::為替API取得失敗")

exchange_row = [today, usd_rate, eur_rate]


# -----------------------------
# 宇宙滞在人数
# -----------------------------

space_url = "http://api.open-notify.org/astros.json"

space_data = fetch_json_with_retry(space_url)

if space_data:

    try:
        people_count = space_data['number']
        space_row = [today, f"{people_count}名"]

        print("::notice::宇宙データ取得成功")

    except Exception as e:

        print(f"::warning::宇宙データ解析失敗 {e}")
        space_row = [today, "取得失敗"]

else:

    print("::warning::宇宙API取得失敗")
    space_row = [today, "取得失敗"]


# -----------------------------
# 今日の名言取得
# -----------------------------

quote_text = None
quote_author = None

quote_url = "https://zenquotes.io/api/today"

quote_data = fetch_json_with_retry(quote_url)

if quote_data:

    try:

        quote_text = quote_data[0]['q']
        quote_author = quote_data[0]['a']

        print("::notice::名言取得成功")

    except Exception as e:

        print(f"::warning::名言解析失敗 {e}")

else:

    print("::warning::名言API取得失敗")


# -----------------------------
# Gemini翻訳
# -----------------------------

# 1. 先に翻訳結果の入れ物を用意し、まずキャッシュ（過去の記録）を探す
translated_text = None
sheet_quote = spreadsheet.worksheet("今日の名言") # 先にシートを開く

cached = None

if quote_text:
    cached = get_cached_translation(sheet_quote, quote_text)

if cached:
    translated_text = cached
    print("::notice::キャッシュ翻訳を使用")

else:
    print("::notice::キャッシュ無し")

# 2. キャッシュがなければ Gemini に頼む
if not translated_text and quote_text:
    try:
        client_ai = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

        prompt = f"""次の英語を自然な日本語に翻訳してください。
{quote_text}
"""

        response_ai = client_ai.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )

        if response_ai and response_ai.text:
            translated_text = response_ai.text.strip()
            print("::notice::AI翻訳成功")

    except Exception as e:
        print(f"::warning::AI翻訳失敗 {e}")

# -----------------------------
# バックアップ翻訳
# -----------------------------

# 3. Geminiもダメならバックアップを「呼び出す」
if not translated_text and quote_text:
    print("::notice::バックアップ翻訳を試行")
    translated_text = backup_translate(quote_text)
    print(f"::notice::翻訳結果 {translated_text}")

# 4. 最後までダメだった場合
if not translated_text:
    translated_text = "翻訳取得失敗"

# -----------------------------
# Sheets書き込み
# -----------------------------

try:

    sheet_ex = spreadsheet.worksheet("為替レート")
    sheet_space = spreadsheet.worksheet("宇宙の滞在者")
    # sheet_quote は上で開いているのでOK

    sheet_ex.append_rows([exchange_row])
    time.sleep(1)

    sheet_space.append_rows([space_row])
    time.sleep(1)

    sheet_quote.append_rows([[today, translated_text, quote_text, quote_author]])

    print("::notice::Sheets書き込み成功")

except Exception as e:

    print(f"::error::スプレッドシート書き込み失敗 {e}")

print("========== JOB END ==========")
