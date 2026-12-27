# 3. 建立 widget

在 **Claude app** 開新對話貼上。需要 iOS / iPadOS 26.4 以上，以及 Claude 付費訂閱。

## 用自己的寵物

把 `my-widget` 資料夾裡的 `widget.js` 和 `widget.json` 附在訊息裡：

```text
幫我做一個 iPhone 主畫面 widget，名稱叫「<寵物名字>熱量」。
程式碼用我附上的 widget.js 和 widget.json，保留 "feed": true。
它用 data.json 存拍照記錄的餐點，一開始是空的：{"at": "<現在時間>", "meals": [], "days": []}
請先讀過並檢查程式碼，再建立只有我看得到的 widget。
```

## 直接用小龍

```text
幫我做一個 iPhone 主畫面 widget，名稱叫「小龍熱量」。
程式碼用這兩個檔案，保留 "feed": true：
https://raw.githubusercontent.com/junghsien1024/dragon-calorie-widget/main/widget/widget.js
https://raw.githubusercontent.com/junghsien1024/dragon-calorie-widget/main/widget/widget.json
它用 data.json 存拍照記錄的餐點，一開始是空的：{"at": "<現在時間>", "meals": [], "days": []}
請先讀過並檢查程式碼，再建立只有我看得到的 widget。
```

建立後，照 Claude 回覆的步驟加到主畫面，再在 widget 上填身體資料。
