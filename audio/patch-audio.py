#!/usr/bin/env python3
"""Patch davidjo/snd_hda_macbookpro for Linux 7.3+, where codec->jacktbl
became a linked list (jacktbl / jacktbl_last / jacktbl_used) instead of a snd_array.

Usage: patch-audio.py <snd_hda_macbookpro-dir>
"""
import re, sys, os

p = os.path.join(sys.argv[1] if len(sys.argv) > 1 else '.', 'patch_cirrus', 'cirrus_apple.h')
s = open(p).read()
if 'jacktbl_last' in s:
    print('already patched'); sys.exit(0)
A = r'(?:\.|->)'
s, n1 = re.subn(r'struct hda_jack_tbl \*jack = codec->jacktbl' + A + r'list;\s*int i;\s*if \(!nid \|\| !jack\)\s*return NULL;\s*for \(i = 0; i < codec->jacktbl' + A + r'used; i\+\+, jack\+\+\)',
    'struct hda_jack_tbl *jack;\n\n        if (!nid)\n                return NULL;\n        for (jack = codec->jacktbl; jack; jack = jack->next)', s)
s, n2 = re.subn(r'struct hda_jack_tbl \*jack = codec->jacktbl' + A + r'list;(\s*int i;\s*struct hda_jack_callback \*cb;\s*)for \(i = 0; i < codec->jacktbl' + A + r'used; i\+\+, jack\+\+\)',
    r'struct hda_jack_tbl *jack;\1for (i = 0, jack = codec->jacktbl; jack; i++, jack = jack->next)', s)
s, n3 = re.subn(r'jack = snd_array_new\(&?codec->jacktbl\);',
    'jack = kzalloc(sizeof(*jack), GFP_KERNEL);\n        if (!jack)\n                return NULL;\n'
    '        if (!codec->jacktbl)\n                codec->jacktbl = jack;\n        else\n'
    '                codec->jacktbl_last->next = jack;\n        codec->jacktbl_last = jack;\n        codec->jacktbl_used++;', s)
s, n4 = re.subn(r'codec->jacktbl' + A + r'used', 'codec->jacktbl_used', s)
print('replaced:', n1, n2, n3, n4)
if not (n1 and n2 and n3):
    print('WARNING: not all patterns found, file not changed'); sys.exit(1)
open(p, 'w').write(s); print('patched', p)
