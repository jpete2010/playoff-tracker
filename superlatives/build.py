#!/usr/bin/env python3
"""Build the superlatives page: build.py data.json out.html"""
import json, sys, os
src = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(sys.argv[1]))
html = open(os.path.join(src, 'page.html')).read()
html = html.replace('/*DATA*/', json.dumps(d, separators=(',', ':')).replace('<', '\\u003c'))
open(sys.argv[2], 'w').write(html)
