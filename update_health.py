import os
import json
import base64
from datetime import date
from garminconnect import Garmin
import google.generativeai as genai

# 1. 保存したログイン済みの鍵（GARMIN_TOKENS）を復元してGarminに接続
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

# 2. Gemini AIで健康アドバイスを生成
genai.configure(api_key=os.environ["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-3.5-flash-lite")

prompt = f"""
あなたはプロの健康管理トレーナーです。以下の本日のGarminデータをもとに、体調評価とアドバイスをJSON形式のみで出力してください。余計な解説やマークダウン記号（```jsonなど）は一切含めないでください。

【本日のデータ】
・睡眠時間: {sleep_hours}時間
・Body Battery: {body_battery}
・ストレスレベル: {stress}
・現在の歩数: {steps}歩
・総消費カロリー: {calories}kcal

【出力するJSONフォーマット】
{{
  "score": 80,
  "condition_summary": "体調の簡潔な一言評価（20文字以内）",
  "exercise_advice": "今日の体調に合わせた具体的な運動や歩行のアドバイス（80文字以内）",
  "calorie_target": "推奨される摂取カロリー目安（例：1,800〜2,000 kcal）と食事のポイント（60文字以内）"
}}
"""

response = model.generate_content(prompt)
ai_text = response.text.strip().replace("```json", "").replace("```", "").strip()
ai_data = json.loads(ai_text)

# 3. アプリ画面用のデータファイル（data.json）として保存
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
