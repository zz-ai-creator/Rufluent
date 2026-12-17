const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-tag-picker.slint');
const extended=process.argv.includes('--extended');
const caret=process.argv.includes('--caret');
const dir=path.resolve(__dirname,caret?'../.local/picker-caret':extended?'../.local/picker-extended':'../.local/picker-keys');
const keys={Space:"Space",Enter:'Return',Escape:'Escape',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',ArrowUp:'UpArrow',ArrowDown:'DownArrow',Backspace:'Backspace',Delete:'Delete',PageUp:'PageUp',PageDown:'PageDown',Tab:'Tab',Home:'Home',End:'End'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join(' ');
// The Node window event API has no IME commit event. Inject only in this
// in-memory fixture to exercise the actual edited handler without a keydown.
let gallery=vmUtf8.read(file);
if(caret){
 const picker=vmUtf8.read(path.resolve(__dirname,'../base/tag-picker.slint'))
  .replace('from "query-text.slint"', 'from "../base/query-text.slint"')
  .replace('from "tag-core.slint"', 'from "../base/tag-core.slint"')
  .replace('from "shadow.slint"', 'from "../base/shadow.slint"')
  .replace('export component RTagPicker inherits Rectangle {',`export component RTagPicker inherits Rectangle {
   out property<string> test-needle: needle;
   out property<bool> test-pending: trimming;
   public function normalize(value:string) { open = true; query = value; match-query(); }
   public function inject(value:string) {
    input.text += value;
    input.set-selection-offsets(input.text.character-count*4,input.text.character-count*4);
    input.edited();
   }`);
 gallery=gallery.replace(/^import .*tag-picker.slint";\r?\nimport .*scoped.slint";/,()=>picker)
  .replace('inherits Window {',`inherits Window {
   out property<string> needle: picker.test-needle;
   out property<bool> pending: picker.test-pending;
   public function normalize(value:string) { picker.normalize(value); }
   public function insert(value:string) { picker.inject(value); }`);
}
const src=gallery.replace('    title:',fields+`
 public function start() { picker.enter(); }
 out property <bool> opened: picker.open;
 out property <int> current: picker.active;
 out property <int> tag: picker.tag-index;

 out property <string> query: picker.query;
 out property <bool> focused: picker.focused;
 FocusScope { focus-on-tab-navigation:true; }
 title:`);
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).PickerDemo;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function verifyTrim(){
 const ui=new Probe();
 const whitespace=Array.from({length:65536},(_,i)=>String.fromCharCode(i)).filter(c=>c.trim()==='');
 assert.equal(whitespace.length,25);
 const mixed=whitespace.join('');
 const values=[...whitespace.map(c=>c+'De'+c+'Sign'+c),
  mixed+' A\ufdd0\ufdd1a\ufdd1b\ufdd0\ufdd0 B '+mixed,
  ' '.repeat(1024)+'Test'+'\u3000'.repeat(512),mixed.repeat(5),
  '\u200bTest\u0085','\u180e',''];
 for(const value of values){
  ui.normalize(value);
  for(let i=0;ui.pending&&i<100;i++)await wait(5);
  assert.equal(ui.pending,false);
  assert.equal(ui.needle,value.trim().toLowerCase());
  assert.equal(ui.query,value);
 }
 ui.normalize(mixed.repeat(5));
 assert.equal(ui.pending,true);
 ui.normalize('  Design ');
 await wait(30);
 assert.equal(ui.needle,'design');
 assert.equal(ui.current,0);
 console.log(values.length,'trim comparisons and pending search replacement passed');
}
async function run(){
 if(caret)await verifyTrim();
 const rows=[];
 for(const c of vmUtf8.json(path.join(dir,'tests.json'))){
  const ui=new Probe({rtl:c.rtl,button:c.button,size:c.size,scheme:c.scheme,long_list:!!c.long,multilingual:!!c.multilingual});
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  ui.start();await wait(25);
  for(const [i,{key,state}] of c.steps.entries()){
   if(key.startsWith('insert:'))ui.insert(key.slice(7));
   else if(key==='wait')await wait(580);else if(key!=='base')for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:ui['k'+key]||key});
   await wait(20);
   const actual=[ui.opened,ui.current,ui.tag,Array.from({length:ui.initial.rowCount()},(_,n)=>ui.initial.rowData(n).text).join("|"),ui.query,ui.focused];
   rows.push({id:c.id,i,key,state,actual,ok:JSON.stringify(state)===JSON.stringify(actual)});
  }
 }
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(rows,null,2));
 const bad=rows.filter(r=>!r.ok);
 console.log(rows.length,'steps',bad.length,'differences');
 for(const id of new Set(bad.map(r=>r.id))){
  const r=bad.find(x=>x.id===id);console.log(id,r.i,r.key,r.state.join('/'),r.actual.join('/'));
 }
 assert.equal(new Set(rows.map(r=>r.id)).size,caret?116:extended?44:36);
 assert.equal(rows.length,caret?658:extended?308:380);
 if(extended){
  const labels=['Équipe','設計','制作','アニメ','자료','Δοκιμή','Проект','مرحبا','文件'];
  for(let group=0;group<4;group++){
   const start=group*11;
   labels.forEach((label,i)=>assert.equal(rows.find(r=>r.id===start+i&&r.key==='Enter').actual[3],label));
   const chosen=rows.filter(r=>r.id===start+10&&r.key==='Enter').map(r=>r.actual[3]);
   assert.deepEqual(chosen,['Item 15','Item 15|Item 6','Item 15|Item 6|Design','Item 15|Item 6|Design|Motion','Item 15|Item 6|Design|Motion|Item 14']);
  }
 }
 assert.equal(bad.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
