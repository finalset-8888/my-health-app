import os
import json
import base64
from datetime import date
from garminconnect import Garmin
import google.generativeai as genai

tokens_data = json.loads(base64.b64decode(os.environ["GARMIN_TOKENS"]).decode("utf-8"))
os.makedirs("./garmin_tokens", exist_ok=True)
for fname, content in tokens_data.items():
    with open(f"./garmin_tokens/{fname}", "w", encoding="utf-8") as f:
        f.write(content)

client = Garmin()
client.login("./garmin_tokens")

today = date.today().isoformat()
stats = client.get_stats(today)
sleep = client.get_sleep_data(today)

steps = stats.get("totalSteps", 0)
calories = stats.get("totalKilocalories", 0)
body_battery = stats.get("bodyBatteryMostRecentValue", "不明")
stress = stats.get("averageStressLevel", "不明")
sleep_seconds = sleep.get("dailySleepDTO", {}).get("sleepTimeSeconds", 0)
sleep_hours = round(sleep_seconds / 3600, 1) if sleep_seconds else 0

genai.configure(api_key=os.environ["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-3.5-flash-lite")

prompt = (
    f"あなたはプロの健康管理トレーナーです。本日のGarminデータ"
    f"(睡眠:{sleep_hours}時間, Body Battery:{body_battery}, ストレス:{stress}, 歩数:{steps}歩, 消費カロリー:{calories}kcal)"
    f"をもとに、JSON形式のみで出力してください。余計な記号は含めないでください。"
    f'フォーマット: {{"score": 80, "condition_summary": "20文字以内の体調一言評価", '
    f'"exercise_advice": "80文字以内の運動・歩行アドバイス", "calorie_target": "60文字以内の推奨摂取カロリー目安と食事ポイント"}}'
)

response = model.generate_content(prompt)
ai_text = response.text.strip().replace("`", "").replace("json", "").strip()
ai_data = json.loads(ai_text)

output = {
    "updated_at": today,
    "steps": steps,
    "calories": calories,
    "body_battery": body_battery,
    "stress": stress,
    "sleep_hours": sleep_hours,
    "score": ai_data.get("score", 75),
    "condition_summary": ai_data.get("condition_summary", "データ取得完了"),
    "exercise_advice": ai_data.get("exercise_advice", "無理のない範囲でウォーキングを行いましょう。"),
    "calorie_target": ai_data.get("calorie_target", "バランスの良い食事を心がけましょう。")
}

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)
