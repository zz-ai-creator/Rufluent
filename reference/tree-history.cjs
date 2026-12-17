const path = require('node:path');
const assert = require('node:assert/strict');
const { chromium } = require('playwright-core');
const { read } = require('../tools/utf8.cjs');
process.env.SLINT_BACKEND = 'winit-skia-software';
const slint = require('slint-ui');
const history = ['Alt+Right','Right','Alt+Left','Alt+Right','Right','Alt+Left','Alt+Right','Right','Right','Alt+Left','Left','Left','Left','Left'];
const spaces = '\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff';
const labels = {Files:spaces.repeat(4)+'Sketch',Notes:'\u3000 Scene',Design:'\u00a01 Design',Export:'\ufeff_Export'};
const search = ['Right','s','Right','s','S','s','1','_','Alt+s','Control+s','Meta+s','s','s','z','1','s'];
const special = {Files:'\u200bFiles',Notes:'\u0085Notes',Design:'\u3000İstanbul',Export:'\t\u212Aelvin'};
const unicode = ['Right','Right','Right','k','f','n','i','s','K'];
async function reference(rtl,steps,labels) {
  const code = require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    const page = await browser.newPage();
    await page.setContent('<div id="root"></div>');
    await page.addScriptTag({content:code});
    await page.evaluate(opts=>window.show(opts),{rtl,labels});
    await page.locator('[data-name="Studio"]').focus();
    const trace = [];
    for(const key of steps) {
      await page.keyboard.press(key.replace(/(Left|Right)/,'Arrow$1'));
      trace.push(await page.evaluate(()=>{
        const rows = [...document.querySelectorAll('[data-name]')];
        return ['Tree',rows.indexOf(document.activeElement),rows.filter(x=>x.ariaExpanded==='true').map(x=>x.dataset.name).join('-'),rows.length].join('/');
      }));
    }
    return trace;
  } finally { await browser.close(); }
}
async function main(){
  const file = path.resolve(__dirname,'../gallery/only-tree.slint');
  const source = read(file).replace('inherits Window {','inherits Window { out property <string> trace: root.title; out property <string> left: Key.LeftArrow; out property <string> right: Key.RightArrow; out property <string> tab: Key.Tab;');
  const fixture = Object.keys(labels).reduce((s,key)=>s
    .replace('inherits Window {','inherits Window { in property <string> test'+key+': "'+key+'";')
    .replace(': "'+key+'",level:',':root.test'+key+',level:'),source);
  for(const key of Object.keys(labels)) assert.ok(fixture.includes('root.test'+key+',level:'));
  const wrapped = fixture.replace('tree := RFlatTree {', [
    'out property <int> history;',
    'host := FocusScope {',
    '  key-pressed(e) => {',
    '    if e.modifiers.alt && (e.text == Key.LeftArrow || e.text == Key.RightArrow) {',
    '      root.history += 1; return accept;',
    '    }',
    '    return reject;',
    '  }',
    '  tree := RFlatTree {'
  ].join(' ')) + '}';
  const {TreeDemo} = slint.loadSource(wrapped,file,{style:'fluent',quiet:true});
  for(const rtl of [false,true]) for(const [steps,values] of [[history,null],[search,labels],[unicode,special]]){
    const expected = await reference(rtl,steps,values);
    const ui = new TreeDemo({rtl});
    if(values) for(const [key,value] of Object.entries(values)) ui["test"+key] = value;
    const send = (type,text)=>ui.window.dispatchEvent({type,text});
    const press = text=>{send('key-pressed',text);send('key-released',text)};
    ui.window.dispatchEvent({type:'window-active-changed',active:true});
    press(ui.tab);
    if(ui.trace.startsWith("Tree/-1/")) press(ui.tab);
    const actual = [];
    for(const step of steps) {
      const [modifier,key] = step.includes('+') ? step.split('+') : [null,step];
      const mod = {Alt:'\u0012',Control:'\u0011',Meta:'\u0017'}[modifier];
      if(mod) send('key-pressed',mod);
      press(({Right:ui.right,Left:ui.left})[key] ?? key);
      if(mod) send('key-released',mod);
      actual.push(ui.trace);
    }
    assert.deepEqual(actual,expected);
    assert.equal(ui.history,steps.filter(step=>/^Alt\+(Right|Left)$/.test(step)).length);
    console.log(rtl?'RTL':'LTR',actual.length,'tree navigation steps matched');
  }
}
main().catch(e=>{console.error(e);process.exitCode=1});
