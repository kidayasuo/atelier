VERSION = 'qr_json 2026-12-06 21:05'     # 版
"""gaiyou.md の引用の中の「> 名前: URL」の行から QR の点の並びを作り、out/qr.json に書く（zu_build.jsx が描く）。"""
import json, os, re, sys
import segno

HERE = os.path.dirname(os.path.abspath(__file__))
md = open(os.path.join(HERE, 'gaiyou.md'), encoding='utf-8').read().split('\n')
out = []
for l in md:
    m = re.match(r'^>\s*(.+?):\s*(https?://\S+)\s*$', l)
    if m:
        q = segno.make(m.group(2), error='m', micro=False)
        mat = [[1 if c else 0 for c in row] for row in q.matrix]
        out.append(dict(name=m.group(1).strip(), url=m.group(2), n=len(mat), m=mat))
od = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out')
json.dump(dict(version=VERSION, qr=out), open(os.path.join(od, 'qr.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print(len(out), [(o['name'], o['n']) for o in out])
