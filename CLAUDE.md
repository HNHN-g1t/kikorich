# KIKORICH project notes for Claude

## ElevenLabs account (IMPORTANT)
- 以後のElevenLabs（Sound Effects生成など）は、**現在ログイン中の「pAm」アカウント**から使用すること（2026-12-05 ユーザー指示）。
- 生成前に `account_get_usage` でアカウントと残クレジットを確認する。別アカウントに切り替わっていたら生成せずユーザーに確認する。
- Phase 1の6テイク（flow BbL2u0wtUpFl1WQYOdPd）は切替前の別アカウントで生成済み。新規生成はpAmアカウント側に新しいflowを作って行う。
- 料金目安：SFXは長さ課金で約10クレジット/秒（1.2秒=12、0.6秒=6。長さ未指定だと約50）。Freeプラン上限 10,000/月。Freeプランは1分あたり同時開始が約12件まで（超過分は失敗・課金なし）。
- 不採用テイクは audio/raw/_rejected/ に移す（audio_process.py は raw 直下のみ処理）。生成前に estimate_only で見積もり、追加生成はユーザー承認後に行う。
- 2026-12-08：ユーザーが有料プラン（Creator、月140,383クレジット）にアップグレード。以降の生成はこのアカウントで行う（flow CedurL9P5MJaj8OHtxkW = 薪の放り投げ積み）。上限やFreeプランの同時実行制限の記述は古い。
- 生成音源の取得元ホスト elevenlabsusercontent.com は Default 環境の allowed hosts に追加済み。

## Pipeline
docs/README.md を参照（Blender 5.3 bpy + Cycles CPU、events_all.json によるフレーム同期ミックス）。
