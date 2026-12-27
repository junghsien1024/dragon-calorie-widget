# 4. 設定拍照記錄

widget 建好後，在 Claude 貼上這段。之後傳食物照片就會自動記錄，不會問問題。

```text
讀這個檔案：https://raw.githubusercontent.com/junghsien1024/dragon-calorie-widget/main/food-log/SKILL.md
把它做成我自己的 skill：
- WIDGET_LINK 換成我的 widget 連結：<你的 widget 連結>
- WIDGET_SLUG 換成這個 widget 的 slug，請你自己查
- WIDGET_NAME 換成我的 widget 名稱：<例如：胖胖熱量>
其他內容不要改。做好後讓我存到我的 Claude 帳號。
```

存好後開一個新對話，傳一張食物照片試試。widget 可能要幾分鐘才會更新。

如果你的 Claude 不能存 skill，把下面這段放進「個人偏好設定」：

```text
我傳食物照片時，直接估算熱量並記錄，不要先問我問題，預設我全部吃完。
記錄到我的 widget（<你的 widget 連結>）的 data.json：
- meals 放最近 7 天的餐點：{"day":"YYYY-MM-DD","meal":"breakfast|lunch|dinner|snack","name":"雞腿便當","kcal":780}
- 7 天以前的 meals，以整天為單位加總到 days：{"day":"YYYY-MM-DD","kcal":1840,"exerciseMin":45}，再從 meals 移除。days 只留最近 30 天。
- 我說有運動時，加到 days 裡那天的 exerciseMin，並把「分鐘 ×（MET − 1）」加到 exerciseMetMin；如果我給了消耗的 kcal，改加到 exerciseKcal。
- 更新 "at" 為現在的 UTC 時間。只改 data.json，不要動其他檔案。
記錄完只回一行：食物、熱量、今天總數。
```
