# 小龍熱量 widget：自己做一個

一個 iPhone widget：顯示今天吃了多少 / 每日上限，旁邊的 3D 小龍會反映你的體態，以及昨天的飲食和運動。

![精實又達標的小龍](images/dragon_fit_happy.png)

## 選一條路

| 你想要 | 需要 | 步驟 |
| --- | --- | --- |
| 直接用小龍 | iPhone | 3 → 4 |
| 自己的寵物，AI 用 Blender 建模 | 電腦、Blender、能執行程式的 AI、GitHub 帳號 | 1（可跳過）→ 2 → 3 → 4 |
| 自己的寵物，AI 只畫圖 | 會畫圖的 AI，以及上面除了 Blender 以外的東西 | 1 → 2 的「沒有 Blender」→ 3 → 4 |

大家都需要：iPhone 或 iPad（iOS / iPadOS 26.4 以上）、最新版 Claude app、Claude 付費訂閱。

## 步驟

每一步都是一段可以直接貼給 AI 的提示詞：

1. [設計角色](prompts/1-design.md)
2. [建模](prompts/2-model.md)
3. [建立 widget](prompts/3-widget.md)
4. [設定拍照記錄](prompts/4-food-log.md)

照片看不準油、醬和份量，熱量是估算值。

## 換成自己的寵物，是怎麼做到的

![同一套動作做出來的柴柴](docs/shiba.png)

![只靠這份說明做出來的企鵝](docs/penguin.png)

體型、動作、表情、打光都寫好了，AI 只要寫一個小小的寵物檔：顏色、耳朵、尾巴、花紋。上面兩隻都是這樣做的，企鵝是一個沒看過這個專案的 AI 只讀這份說明做出來的。

| 檔案 | 用途 |
| --- | --- |
| [`.claude/skills/pet-modeler/SKILL.md`](.claude/skills/pet-modeler/SKILL.md) | 給 AI 的建模說明。用 Claude Code 打開這個資料夾就會自動載入 |
| [`AGENTS.md`](AGENTS.md) | 給 Codex 等其他 AI 的入口 |
| [`pets/dragon.py`](.claude/skills/pet-modeler/pets/dragon.py)、[`pets/shiba.py`](.claude/skills/pet-modeler/pets/shiba.py)、[`pets/penguin.py`](.claude/skills/pet-modeler/pets/penguin.py) | 三個寵物檔範例 |
| [`scripts/petkit.py`](.claude/skills/pet-modeler/scripts/petkit.py) | 5 種體型 × 14 種動作的算圖引擎 |
| [`scripts/check_images.py`](.claude/skills/pet-modeler/scripts/check_images.py) | 檢查 70 張圖，並拼成總覽圖 |
| [`scripts/make_widget.py`](.claude/skills/pet-modeler/scripts/make_widget.py) | 產生你的寵物的 widget 檔案 |
| [`food-log/SKILL.md`](food-log/SKILL.md) | 拍照記錄的說明，存到你的 Claude 帳號用 |

請用原創角色，不要用有版權的角色。放圖片的 GitHub repo 是公開的，不要放食物照片或身體資料。

## 小龍怎麼變

| 昨天 | 動作（檔名） |
| --- | --- |
| 吃不到上限的 80% | 餓肚子 `hungry` |
| 運動 30 分鐘以上，或消耗 120 kcal 以上 | 熱血 `fired` |
| 超過上限的 105% | 吃撐 `stuffed` |
| 介於 80–105% | 開心 `happy` |
| 沒有紀錄 | 等待 `waiting` |

同時符合多項時，採用較上面的一項。

小龍還會有反應：

| 什麼時候 | 動作（檔名） |
| --- | --- |
| 點一下小龍 | 依昨天的狀態反應：`hungrytap`、`firedtap`、`stuffedtap`、`happytap`、`waitingtap` |
| 記錄食物後 | 吃東西 `eat` |
| 晚上 10 點到早上 5 點 | 睡覺 `sleep` |
| 早上 5 點到 8 點 | 伸懶腰 `stretch` |
| 上午 11 點到下午 3 點，午餐還沒記錄 | 等午餐 `meal` |

體型看 BMI：`frail` 過瘦、`normal` 標準、`chubby` 圓潤、`round` 超圓。BMI 在健康範圍，而且近 7 天至少 4 天達標，就會變成 `fit` 精實。

## 熱量怎麼算

用 Mifflin-St Jeor 公式乘上活動係數。減重時減 20%，最多 500 kcal；增重時加 300 kcal。每日上限不低於 1,200（女）或 1,500（男）kcal，目標體重不低於 BMI 18.5，未滿 18 歲不設減重目標。

這是一般成人的估算值，不是醫療建議。懷孕、有慢性病或飲食失調經驗的人，請先問醫師或營養師。

## 隱私

身體資料只存在你的手機上，不會進這個 repo。刪除 widget 就會一起刪掉，也不會備份。
