# KIKORICH コンセプトムービー 制作パイプライン

> **ElevenLabs利用アカウント：以後は現在ログイン中の「pAm」アカウントを使用する**（2026-12-05 指示）。生成前に残クレジットとアカウントを確認すること。詳細は ../CLAUDE.md。

## 構成
| パス | 内容 |
|---|---|
| scripts/lib.py | 共通：プロシージャルモデル／マテリアル／一人称リグ（振りかぶり→接触→食い込み）／弾道計算／イベント記録 |
| scripts/s01_s02.py … s07.py | 各シーンのビルドスクリプト（Blender 5.3 / bpy、Cycles CPU） |
| blender/*.blend | 生成済みシーンファイル |
| blender/events_all.json | 全165サウンドイベント（frame, time, sound, var, pan, gain_db） |
| scripts/render.py / render_all.sh | レンダリング（再開可能） |
| audio/sound_manifest.json | ElevenLabs生成プロンプト・テイク数・優先度 |
| scripts/audio_process.py | raw → 48kHz/24bit WAVマスター（EQ・無音トリム・オンセット検出・-3dBFSピーク） |
| scripts/audio_mix.py | フレーム同期ミックス（オンセット＝接触フレーム、±3%ピッチ、パン、森/室内リバーブ、-1dBFSセーフティリミッター） |
| scripts/assemble.sh | 連番PNG＋ミックス → MP4 |

## タイムライン（30fps）
| シーン | フレーム | 主要イベント |
|---|---|---|
| S01 森の朝 | 0–119 | 切り株に刺さった斧、ゆっくりプッシュイン |
| S02 伐採 | 120–419 | 打撃 150,184,214,246,275,306 ／ 軋み 314 ／ 倒木着地 405（16m剛体の転倒を物理計算、0.65倍速） |
| S03 枝払い | 420–629 | 16カット 440〜601（10–12f間隔）、枝は1つの山に集積 |
| S04 製材 | 630–899 | 押し 645+24n／引き 657+24n（8往復）、切り離し 840、着地 851 |
| S05 薪割り | 900–1304 | 15打 940→1293（間隔34f→18fに等比加速）、1→2→4→8→16分割 |
| S06 蓄積と発展 | 1305–1499 | 薪積み 1327,1352 ／ タイムラプス：馬車搬出、ログハウス建築、日没 |
| S07 一日の終わり | 1500–1799 | ストーブ投入 1519,1544,1569 ／ マッチ 1603 ／ 着火 1632 ／ 扉閉 1688 ／ 注ぐ 1704 ／ 着席 1741 |

## サウンド同期
各イベントは「道具が木に接触するフレーム」で記録。audio_process.py が各素材のアタック（ピーク比-12dB到達点）を検出し、
audio_mix.py がそのアタックを接触フレームの時刻に一致させて配置する。`audio_mix.py --clicks` で同期確認用クリックを生成可能。

## Windows / Blender アプリで実行する場合
- スクリプトは `python3 xxx.py`（bpyモジュール）でも `blender -b -P scripts/xxx.py -- 引数` でも動く（`--` 以降を引数として読む）。
  例：`blender -b -P scripts/dwarf_lookdev.py -- 100 128 hit`
- GPUを使う場合はスクリプト内の `sc.cycles.device = 'CPU'` を `'GPU'` にし、Blenderのプリファレンスで CUDA/OptiX を有効化する。
- `audio/master/` と `audio/mix/` はリポジトリに含まれない。`python scripts/audio_process.py`（numpy + ffmpeg が必要）で `audio/raw/` から再生成してから `scripts/asmr_pakan_karan.py` を実行する。
- **ドワーフ薪割りASMRアニメ（GPU高画質）**：`scripts/dwarf_anim.py` が `dwarf_lookdev.py` のシーンに、
  `audio/mix/asmr_pakan_karan_events.json` の時刻どおりの動きを焼き込む（パカーンの瞬間に刃が丸太上面に接触、
  カランの瞬間に割れた半分が地面に着地、休み中に次の丸太が出現）。GPUは OptiX > CUDA > HIP > oneAPI > Metal を自動選択
  （`DEVICE=CPU` などで指定可）。レンダは再開可能（出力済みフレームはスキップ）。最後にBlender内蔵FFmpegで音声付きMP4を書き出す。
  - 画風（2026-12-07〜）：アウトラインなし・面取りベベルで角を出すトイ調、木はローポリ。ヒゲは Shrinkwrap(外側のみ・前方投影)で体/ベルト/バックルに食い込まない。
    旧画風に戻す場合は環境変数 `OUTLINE=1`（茶色アウトライン）／`CLAY=1`（粘土の凹凸）。
  - 試し撮り：`blender -b -P scripts/dwarf_anim.py -- 100 256 25,37 render`
  - 本番：`blender -b -P scripts/dwarf_anim.py -- 100 256`（1080×1920 / 30fps / 998フレーム → `render/dwarf_asmr.mp4`）
  - 同期用の `audio/mix/asmr_pakan_karan.m4a` と `_events.json` はリポジトリに含めてあるので、音源の再生成は不要。
- `scripts/assemble.sh` と `scripts/render_all.sh` は Linux の絶対パス（/home/user/kikorich）を含むので、Windows では読み替える。
