"""Optional isolated browser interaction regression; pip install playwright, playwright install chromium.
Run python tools/test_studio_ui.py [chromium executable]. API responses are fixtures, not live rendering.
"""
from playwright.sync_api import sync_playwright,expect
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from src.composer import FAMILIES,HULLS,SIZES
from src.render_variants import DIRS
cat=dict(families=FAMILIES,hulls=HULLS,sizes=SIZES,headings=DIRS,preview_headings=['SW','S'])
html=(root/'ui/index.html').read_text()
# In-memory fixture for isolated DOM/state testing. No browser network access.
fixture=r'''<script>
const memory={};Object.defineProperty(window,'localStorage',{value:{getItem:k=>memory[k]??null,setItem:(k,v)=>memory[k]=v}});
const catalogue=CATALOGUE, runs={}, calls=[];let serial=0;
function make(q,n,o){let r={id:`g${q.generation}-${q.family}-${n}-${o}`,generation:q.generation,family:q.family,length_px:n,ordinal:o,strength:q.strength,seed:q.seed,hull_id:'fixture',label:'fixture',pixel_hints:q.pixel_hints?'semantic':'off'};return item(r,q.all_headings)}
function item(r,full){return {recipe:r,images:Object.fromEntries((full?catalogue.headings:catalogue.preview_headings).map(d=>[d,'data:,'])),sheet:'data:,',production_sheet:'data:,',sheet_size:[273,86],geometry:{}}}
function find(ref){return runs[ref.run].items.find(it=>it.recipe.id===ref.id)}
function create(items){let id=(++serial).toString(16).padStart(16,'0');runs[id]={id,status:'complete',total:items.length,done:items.length,items};return {job:id}}
window.fetch=async(path,opts)=>{let q=opts?.body?JSON.parse(opts.body):null;calls.push([path,q]);let data;if(path==='/api/catalog')data=catalogue;else if(path.startsWith('/api/job/'))data=runs[path.split('/').pop()];else if(path==='/api/generate'){let ns=q.size==='all'?catalogue.sizes.filter(n=>catalogue.hulls.some(h=>h.generation===q.generation&&h.length_px===n&&h.families.includes(q.family))):[+q.size];data=create(ns.flatMap(n=>Array.from({length:q.count},(_,o)=>make(q,n,o))))}else if(path==='/api/reroll'||path==='/api/reroll-batch'){data=create((q.items||[q]).map(x=>item({...find(x).recipe,seed:q.seed,strength:q.strength},q.all_headings)))}else if(path==='/api/inspect'){data=create([item(find(q).recipe,true)])}else if(path==='/api/reroll-overlay'){data=create([item(find(q).recipe,q.all_headings)])}else throw Error(path);return {ok:!!data,json:async()=>data}};
</script>'''.replace('CATALOGUE',json.dumps(cat))
html=html.replace('</head>',fixture+'</head>')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=sys.argv[1] if len(sys.argv)>1 else None,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
 expect(page.locator('#status')).to_have_text('Ready');assert page.locator('#size').input_value()=='all'
 page.locator('#size').select_option('64');expect(page.locator('#status')).to_have_text('Ready');page.locator('#options summary').click();page.locator('#count').fill('2');page.locator('#count').press('Tab');page.locator('#generate').click();expect(page.locator('#status')).to_contain_text('Complete · 2 candidates');expect(page.locator('.candidate')).to_have_count(2);page.locator('#options summary').click();
 page.locator('[data-keep="0"]').check();page.locator('[data-select="1"]').check();expect(page.locator('#export')).to_have_text('Export (1)');assert page.locator('[data-reroll="0"]').is_disabled();assert page.locator('[data-reroll="1"]').is_enabled();first=page.evaluate('items[0].run');second=page.evaluate('items[1].run')
 page.locator('button[data-family="gcv"][data-gen="4"]').click();expect(page.locator('#status')).to_have_text('Ready');expect(page.locator('.candidate')).to_have_count(0);page.locator('button[data-family="gcv"][data-gen="3"]').click();expect(page.locator('#status')).to_have_text('Restored 2 candidates');assert page.locator('#size').input_value()=='64';assert page.locator('[data-keep="0"]').is_checked();assert page.locator('[data-select="1"]').is_checked();assert page.evaluate('items[0].run')==first
 page.locator('#options summary').click();page.locator('#strength').select_option('0');page.locator('#allhead').check();page.locator('#rerollall').click();expect(page.locator('#status')).to_contain_text('Reroll complete');assert page.evaluate('items[0].run')==first;assert page.evaluate('items[1].run')!=second;assert page.evaluate('items[1].recipe.strength')==1;assert page.evaluate('Object.keys(items[1].images).length')==2;assert not page.locator('[data-select="1"]').is_checked()
 page.locator('#count').fill('1');page.locator('#count').press('Tab');page.locator('#allhead').uncheck();page.locator('#generate').click();expect(page.locator('#status')).to_contain_text('Complete · 1 candidates');assert page.evaluate('items[0].run')==first
 page.locator('[data-inspect="0"]').click();expect(page.locator('#inspectImages img')).to_have_count(1);page.locator('#close').click();page.locator('[data-select="0"]').check();assert page.locator('#export').is_enabled()
 page.locator('#size').select_option('all');expect(page.locator('#status')).to_have_text('Ready');page.locator('#count').fill('1');page.locator('#count').press('Tab');page.locator('#generate').click();expect(page.locator('#status')).to_contain_text('Complete');assert page.locator('#gallery table').count()==1;page.locator('#size').select_option('64');expect(page.locator('#status')).to_have_text('Restored 1 candidates');assert page.locator('[data-keep="0"]').is_checked();page.evaluate('async()=>{const saved=load();const [f,g,n]=saved.split(":");await openSpace(f,+g,n,true)}');expect(page.locator('#status')).to_have_text('Restored 1 candidates');assert page.locator('[data-keep="0"]').is_checked();assert not errors,errors;print('PASS isolated Chromium DOM: catalogue navigation, generation, independent Keep/Export, workspace switching, reroll invariants, retained regeneration, inspect, full range.');b.close()
