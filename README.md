# 小龍熱量 widget：自己做一個

一個 iPhone widget：顯示今天吃了多少 / 每日上限，旁邊的 3D 小龍會反映你的體態，以及昨天的飲食和運動。

![精實又達標的小龍](images/dragon_fit_happy.png)

## 需要準備

- Claude Pro、Max 或 Ultra 訂閱
- iPhone 或 iPad，iOS / iPadOS 26.4 以上，以及最新版 Claude app
- 只有想換寵物時才需要：電腦、[Blender](https://www.blender.org/)、可放圖片的公開 GitHub repo

## 做法一：直接用小龍

1. 在 Claude 開新對話，貼上這段：

   ```text
   幫我做一個 iPhone 主畫面 widget，名稱叫「小龍熱量」。
   程式碼用這個檔案：https://raw.githubusercontent.com/junghsien1024/dragon-calorie-widget/main/widget/widget.js
   它用 data.json 存拍照記錄的餐點（"feed": true），圖片來自 raw.githubusercontent.com。
   data.json 一開始是空的：{"at": "<現在時間>", "meals": [], "days": []}
   請先讀過並檢查程式碼，再建立只有我看得到的 widget。
   ```

2. 在 iPhone 的 Claude app 打開同一個對話，照卡片上的指示加到主畫面。
3. 在 widget 上依序設定生理性別、年齡、身高、體重、目標體重和運動習慣。用中或大尺寸設定比較快。

## 拍照記錄

把這段存到 Claude 的個人偏好設定，並換成你自己的 widget 連結：

```text
我傳食物照片時，直接估算熱量並記錄，不要先問我問題，預設我全部吃完。
記錄到我的 widget「小龍熱量」（<你的 widget 連結>）的 data.json：
- meals 只放今天的餐點：{"day":"YYYY-MM-DD","meal":"breakfast|lunch|dinner|snack","name":"雞腿便當","kcal":780}
- 今天以前的 meals 先加總到 days：{"day":"YYYY-MM-DD","kcal":1840,"exerciseMin":45}，再從 meals 移除。days 只留最近 30 天。
- 我說有運動時，加到 days 裡今天的 exerciseMin，並把「分鐘 ×（MET − 1）」加到 exerciseMetMin；如果我給了消耗的 kcal，改加到 exerciseKcal。
- 更新 "at" 為現在的 UTC 時間。只改 data.json，不要動其他檔案。
記錄完只回一行：食物、熱量、今天總數。我說份量不對時，再修正那一筆。
```

之後在 Claude app 拍食物並送出就好。照片看不準油、醬和份量，熱量是估算值。

## 做法二：換成自己的寵物

1. 填好寵物設定卡：

   | 欄位 | 小龍的範例 |
   | --- | --- |
   | 物種 | 小龍 |
   | 個性 | 愛吃、愛面子 |
   | 胖的時候 | 圓成一顆球，飛不起來 |
   | 精實的時候 | 展翅，眼神銳利 |
   | 會跟著變的部位 | 翅膀、尾巴、火焰 |

2. 用圖片工具生成角色的正面、側面、背面圖。請用原創角色，不要用有版權的角色。
3. 把設定卡、角色圖和 `blender/dragon.py` 交給 Claude Code，請它照同樣的 5 種體型和 14 種動作改成你的寵物。
4. 算圖：

   ```sh
   /Applications/Blender.app/Contents/MacOS/Blender -b -P blender/dragon.py -- --size 600 --samples 96 --out images
   ```

   先加上 `--only normal:hungry,round:happy --size 300 --samples 16` 試算兩張。

5. 圖片取名為 `<寵物>_<體型>_<動作>.png`，放到你自己的公開 repo，再修改 `widget.js` 最上面的 `IMAGES` 和 `PET`。

## 小龍怎麼變

| 昨天 | 動作（檔名） |
| --- | --- |
| 吃不到上限的 80% | 餓肚子 `hungry` |
| 運動 30 分鐘以上 | 熱血 `fired` |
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
