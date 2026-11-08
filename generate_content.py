"""離線內容生成腳本：呼叫 LLM 產生遊戲題庫，驗證格式後寫入 data.js。

用法：
    pip install anthropic
    export ANTHROPIC_API_KEY=你的key        # 只放在本機環境變數，不要上傳
    python generate_content.py              # 產生 data.generated.js

確認內容 OK 後，再手動覆蓋 data.js（人工篩選也是流程的一部分）。
可以改用任何 LLM API，只要輸出符合下面的 JSON 結構即可。
"""
import json
import os
import re
import sys

import anthropic

MODEL = os.environ.get("MODEL", "claude-sonnet-5-5")
INGREDIENTS = ["egg", "scallion", "chili", "cilantro", "shrimp", "ham", "corn", "garlic", "cheese", "pineapple"]
PERSONALITIES = ["gentle", "funny", "sharp", "foodie"]
TIERS = ["S", "A", "B", "C", "D"]

CUSTOMER_PROMPT = f"""你是夜市炒飯遊戲的編劇。請生成 9 位風格各異的台灣夜市客人。
只輸出 JSON 陣列，每個元素格式：
{{"name": 客人稱呼, "emoji": 一個 emoji, "personality": {PERSONALITIES} 其中之一,
  "line": 客人點餐台詞（口語、有個性，30~50 字，需自然提到所有要求）,
  "need": {{食材id: 份數(1~3)}}, "ban": [不要的食材id]}}
食材 id 只能使用：{INGREDIENTS}。need 與 ban 不可重複。need 2~4 種。台詞必須與 need/ban 完全一致。"""

COMMENT_PROMPT = f"""你是夜市炒飯遊戲的編劇。為 {PERSONALITIES} 四種個性的客人，
各寫 S/A/B/C/D 五個評價等級（S 最好、D 最差）的食後評語，每個等級 2 句，每句 15~30 字。
個性：gentle 溫柔體貼、funny 搞笑誇張、sharp 毒舌急躁、foodie 美食評論家口吻。
只輸出 JSON：{{個性: {{等級: [句子, 句子]}}}}"""


def ask(client, prompt):
    msg = client.messages.create(model=MODEL, max_tokens=4000, messages=[{"role": "user", "content": prompt}])
    text = msg.content[0].text
    match = re.search(r"[\[{].*[\]}]", text, re.S)  # 容忍模型多說的話
    return json.loads(match.group(0))


def validate_customers(cs):
    assert isinstance(cs, list) and len(cs) >= 5, "客人數量不足"
    for c in cs:
        assert c["personality"] in PERSONALITIES, f"個性錯誤：{c}"
        assert c["need"] and all(k in INGREDIENTS and 1 <= v <= 3 for k, v in c["need"].items()), f"need 錯誤：{c}"
        assert all(k in INGREDIENTS and k not in c["need"] for k in c["ban"]), f"ban 錯誤：{c}"


def validate_comments(cm):
    for p in PERSONALITIES:
        for t in TIERS:
            assert len(cm[p][t]) >= 1, f"缺少評語：{p}/{t}"


def main():
    client = anthropic.Anthropic()
    for attempt in range(3):  # 格式不合格就重新生成
        try:
            customers = ask(client, CUSTOMER_PROMPT)
            validate_customers(customers)
            comments = ask(client, COMMENT_PROMPT)
            validate_comments(comments)
            break
        except (AssertionError, KeyError, json.JSONDecodeError) as e:
            print(f"第 {attempt + 1} 次驗證失敗：{e}", file=sys.stderr)
    else:
        sys.exit("三次都失敗，請調整 prompt")

    # 沿用現有 data.js 的食材與稱號，只替換客人與評語
    base = open("data.js", encoding="utf-8").read()
    data = json.loads(re.search(r"window\.GAME_DATA = (\{.*\});", base, re.S).group(1))
    data["customers"], data["comments"] = customers, comments
    with open("data.generated.js", "w", encoding="utf-8") as f:
        f.write("window.GAME_DATA = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n")
    print("已輸出 data.generated.js，請人工檢查後再覆蓋 data.js")


if __name__ == "__main__":
    main()
