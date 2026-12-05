"""Build index.html (static viewer page for Vercel / any static host) from the repo contents.

python3 scripts/make_index.py   -> index.html at the repo root
Shows: overview, scene timeline, preview movie (if render/kikorich_preview.mp4 exists),
and every ElevenLabs SFX take in audio/raw as a playable list.
"""
import os, json, glob, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = json.load(open(os.path.join(ROOT, 'audio', 'sound_manifest.json')))

JA = {
    'LOG_SPLIT': '薪割り（パカーン）', 'BRANCH_CUT': '枝払い', 'SAW_PUSH': '鋸・押し', 'SAW_PULL': '鋸・引き',
    'AXE_IMPACT': '斧の打撃（伐採）', 'TREE_CRACK': '幹の軋み・裂け', 'TREE_FALL': '倒木', 'WOOD_LAND': '割れた薪の着地',
    'WOOD_STACK': '薪を積む', 'WOOD_PLACE': '玉を台に置く', 'BRANCH_LAND': '枝が山に落ちる', 'LOG_DROP': '玉切りの落下',
    'WOOD_CRACK_SMALL': '切り離しの割れ', 'LOG_THUD': 'ログ壁に丸太', 'HORSE_CART': '馬車', 'FOREST_AMBIENCE': '朝の森（環境音）',
    'EVENING_AMBIENCE': '夕方の森（環境音）', 'STOVE_DOOR_OPEN': 'ストーブ扉・開', 'STOVE_DOOR_CLOSE': 'ストーブ扉・閉',
    'STOVE_LOAD': '薪をくべる', 'MATCH_STRIKE': 'マッチ', 'FIRE_CATCH': '着火', 'STOVE_FIRE': 'ストーブの火（ループ）',
    'WHISKEY_POUR': 'ウイスキーを注ぐ', 'CHAIR_LEATHER': '革の椅子', 'ROOM_TONE_EVENING': '室内の静けさ（ループ）',
}
SCENES = [
    ('S01', '森の朝', '0:00–0:04', '切り株に刺さった斧、ゆっくりプッシュイン'),
    ('S02', '伐採', '0:04–0:14', '斧6打 → 軋み → 16mの木が物理計算で倒れる'),
    ('S03', '枝払い', '0:14–0:21', '鉈で16カット、枝が山になっていく'),
    ('S04', '製材', '0:21–0:30', '横挽き鋸の押し引き8往復、年輪が現れる'),
    ('S05', '薪割り', '0:30–0:43', '1→2→4→8→16分割、テンポが加速。「パカーン」が主役'),
    ('S06', '蓄積と発展', '0:43–0:50', '薪積み、馬車、小屋からログハウスへ（タイムラプス）'),
    ('S07', '一日の終わり', '0:50–1:00', 'ストーブ、マッチ、火、ウイスキー、革の椅子。火の音で終わる'),
]


def main():
    e = html.escape
    raw = sorted(glob.glob(os.path.join(ROOT, 'audio', 'raw', '*.mp3')))
    by = {}
    for p in raw:
        sid = os.path.basename(p)[:-4].rsplit('_', 1)[0]
        by.setdefault(sid, []).append(os.path.relpath(p, ROOT))
    order = [k for k in MAN if not k.startswith('_')]
    total = sum(len(v) for v in by.values())

    video = os.path.exists(os.path.join(ROOT, 'render', 'kikorich_preview.mp4'))
    vid_html = ('<video src="render/kikorich_preview.mp4" controls playsinline preload="metadata"></video>'
                if video else '<div class="pending">プレビュー動画はレンダリング中です（完成後にここで再生できます）</div>')

    scenes = ''.join(f'<tr><td class="mono">{a}</td><td>{e(b)}</td><td class="mono">{c}</td><td>{e(d)}</td></tr>'
                     for a, b, c, d in SCENES)

    sounds = []
    for sid in order:
        files = by.get(sid, [])
        if not files:
            continue
        v = MAN[sid]
        takes = ''.join(f'<li><span class="mono">{e(os.path.basename(f)[:-4])}</span>'
                        f'<audio src="{e(f)}" controls preload="none"></audio></li>' for f in files)
        sounds.append(
            f'<details><summary><b>{e(JA.get(sid, sid))}</b> <span class="mono dim">{sid}</span>'
            f'<span class="count">{len(files)} takes</span></summary>'
            f'<p class="prompt">{e(v.get("prompt", ""))}</p><ul>{takes}</ul></details>')

    page = f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>KIKORICH</title>
<style>
:root{{--bg:#16130f;--card:#211c16;--line:#3a3127;--ink:#efe6d8;--dim:#a8998a;--acc:#d9a05b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif}}
main{{max-width:880px;margin:0 auto;padding:40px 20px 80px}}
h1{{font-size:40px;letter-spacing:.12em;margin:0}}h2{{font-size:18px;margin:44px 0 12px;color:var(--acc)}}
.sub{{color:var(--dim);margin:4px 0 0}}.mono{{font-family:ui-monospace,Menlo,monospace;font-size:13px}}.dim{{color:var(--dim)}}
video{{display:block;width:100%;max-width:360px;aspect-ratio:9/16;background:#000;border-radius:10px;margin:0 auto}}
.pending{{border:1px dashed var(--line);border-radius:10px;padding:28px;text-align:center;color:var(--dim)}}
table{{width:100%;border-collapse:collapse}}td{{padding:8px 6px;border-bottom:1px solid var(--line);vertical-align:top}}
details{{background:var(--card);border:1px solid var(--line);border-radius:8px;margin:8px 0;padding:10px 14px}}
summary{{cursor:pointer;display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}}.count{{margin-left:auto;color:var(--dim);font-size:13px}}
.prompt{{color:var(--dim);font-size:13px;margin:8px 0}}ul{{list-style:none;padding:0;margin:0}}
li{{display:flex;align-items:center;gap:12px;padding:4px 0;flex-wrap:wrap}}audio{{height:32px;flex:1;min-width:220px}}
a{{color:var(--acc)}}footer{{margin-top:48px;color:var(--dim);font-size:13px}}
</style></head><body><main>
<h1>KIKORICH</h1>
<p class="sub">きこりっち ― 一人称視点の木こりASMRコンセプトムービー（9:16 / 30fps / 約60秒）</p>
<p>森の朝から、伐採・枝払い・製材・薪割り・積み上げを経て、夜のストーブの火で終わる1日。Blender（Python）で全カットをプロシージャル生成し、
効果音はElevenLabs Sound Effectsで1アクションずつ個別に生成、接触フレームにフレーム単位で同期させています。BGM・ナレーション・UIなし。</p>
<h2>プレビュー動画</h2>{vid_html}
<h2>シーン構成</h2><table>{scenes}</table>
<h2>効果音テイク（{total}本 / {len(sounds)}種）</h2>
<p class="dim">各テイクは個別素材。本編ではEQ・トリム・リバーブ・パンを加えて配置しています。</p>
{''.join(sounds)}
<footer>Source: <a href="https://github.com/HNHN-g1t/kikorich">github.com/HNHN-g1t/kikorich</a> ・ このページは scripts/make_index.py で自動生成</footer>
</main></body></html>
'''
    open(os.path.join(ROOT, 'index.html'), 'w').write(page)
    print('index.html written:', total, 'takes,', len(sounds), 'ids, video' if video else 'no video yet')


if __name__ == '__main__':
    main()
