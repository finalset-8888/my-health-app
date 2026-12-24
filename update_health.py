import os, json, base64
from datetime import date
from garminconnect import Garmin
import google.generativeai as genai

STEP_GOAL = 1000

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

bp_text = "記録なし"
try:
    bp_data = client.get_blood_pressure(today, today)
    summaries = bp_data.get("measurementSummaries", [])
    if summaries and summaries[0].get("measurements"):
        latest = summaries[0]["measurements"][-1]
        bp_text = f"{latest.get('systolic', '--')}/{latest.get('diastolic', '--')} mmHg (脈拍:{latest.get('pulse', '--')})"
except Exception:
    bp_text = "取得不可"

genai.configure(api_key=os.environ["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-3.5-flash-lite")

prompt = (
    f"あなたはリハビリ専門の健康管理トレーナーです。ユーザーは12月9日に人工股関節の手術を受けたばかりで、"
    f"股関節への負担を避けるため1日の歩数上限を{STEP_GOAL}歩に設定しています。"
    f"本日のデータ(睡眠:{sleep_hours}時間, Body Battery:{body_battery}, ストレス:{stress}, 歩数:{steps}歩/上限{STEP_GOAL}歩, 血圧:{bp_text}, 消費カロリー:{calories}kcal)"
    f"をもとに、JSON形式のみで出力してください。余計な記号は含めないでください。"
    f'フォーマット: {{"score": 80, "condition_summary": "20文字以内の体調一言評価", "exercise_advice": "80文字以内の股関節に優しい運動・歩行アドバイス", "calorie_target": "60文字以内の推奨摂取カロリー目安と食事ポイント"}}'
)

response = model.generate_content(prompt)
ai_text = response.text.strip().replace("`", "").replace("json", "").strip()
ai_data = json.loads(ai_text)

output = {
    "updated_at": today,
    "steps": steps,
    "step_goal": STEP_GOAL,
    "blood_pressure": bp_text,
    "calories": calories,
    "body_battery": body_battery,
    "stress": stress,
    "sleep_hours": sleep_hours,
    "score": ai_data.get("score", 75),
    "condition_summary": ai_data.get("condition_summary", "データ取得完了"),
    "exercise_advice": ai_data.get("exercise_advice", "無理のない範囲でリハビリを行いましょう。"),
    "calorie_target": ai_data.get("calorie_target", "バランスの良い食事を心がけましょう。")
}

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)
if hasattr(client, "garth"):
    client.garth.dump("./garmin_tokens")
elif hasattr(client, "client") and hasattr(client.client, "dump"):
    client.client.dump("./garmin_tokens")
