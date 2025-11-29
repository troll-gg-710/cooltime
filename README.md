# Cooldown Heist Timer Discord Bot

強盗名称ごとのクールタイムを管理し、10分前通知と終了通知をしてくれる Discord Bot です。  
UI ボタンで操作でき、JSON で永続化されます。

## 機能

- `/menu`  
  - 名称追加（モーダル入力）
  - 強盗ごとのクールタイム開始（色付きボタン）
  - クールタイム編集（+10分 / +30分 / 手動延長 / 終了）
- `/list`  
  - 進行中のクールタイム一覧を表示
- 自動通知
  - 終了10分前に通知
  - 終了時に通知
- JSON 永続化
  - `cooldowns.json` / `names.json` に保存・復元

## 使い方

1. `bot.py` を開き、上部の `TOKEN` と `NOTIFY_CHANNEL_ID` を自分の環境に合わせて書き換える。
2. ライブラリをインストール:

```bash
pip install -r requirements.txt
```

3. 起動:

```bash
python bot.py
```

4. Discord サーバーで `/menu` を打つと管理UIが出ます。
