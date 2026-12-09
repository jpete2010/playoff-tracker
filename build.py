#!/usr/bin/env python3
"""Build index.html from data JSON (argv[1]) into argv[2], and write the small db payload to argv[3]."""
import json, sys, os
src = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(sys.argv[1]))
rd = lambda f: open(os.path.join(src, f)).read()
html = (rd('head.html') + rd('body.html') + '<script id="seed" type="application/json">'
        + json.dumps(d, separators=(',', ':')).replace('<', '\\u003c') + '</script>\n<script>\n' + rd('logic.js')
        + '\n</script>\n<script>\n' + rd('app.js') + '</script>\n</body></html>\n')
open(sys.argv[2], 'w').write(html)
payload = {"week": d["week"], "updatedAt": d["updatedAt"], "live": [g for g in d["games"] if g["wk"] == d["week"]]}
json.dump(payload, open(sys.argv[3], 'w'), separators=(',', ':'))
