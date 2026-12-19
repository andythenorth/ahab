"""Shared global navigation for every served Studio/vocabulary page."""
import re
from html import escape

LINKS=(('/', 'Studio'),('/materials','Materials'),('/decals','Decals'),('/meshes','Meshes'),('/components','Components'),('/specimens','Specimens'),('/hulls','Hulls'),('/primitives','Primitives'),('/equipment','Equipment'),('/deck-cargo','Deck cargo'),('/fishing','Fishing'),('/hovercraft','Hoverzellepin'))

def with_navigation(html, path):
    links=' · '.join('<a href="'+url+'"'+(' aria-current="page"' if url==path else '')+'>'+escape(label)+'</a>' for url,label in LINKS)
    nav='<nav id="global-navigation" aria-label="Global navigation" style="position:sticky;top:0;z-index:20;background:Canvas;font:initial">'+links+'<hr></nav>'
    # Legacy compact HTML pages omit an explicit body tag; insert before their first heading.
    body=re.search(r'<body\b[^>]*>',html,flags=re.I)
    if body:return html[:body.end()]+nav+html[body.end():]
    heading=re.search(r'<h1\b',html,flags=re.I)
    if heading:return html[:heading.start()]+'<body>'+nav+html[heading.start():]
    raise ValueError('UI page has no body or heading')
