const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-grid.slint');
const src=fs.readFileSync(file,'utf8').replace('inherits Window {',`inherits Window {
 out property <string> kTab: Key.Tab;
 out property <string> kBacktab: Key.Backtab;
 out property <string> kShift: Key.Shift;
 out property <string> kEnter: Key.Return;
 out property <string> kSpace: Key.Space;
 `);
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).GridSample;
const dir=path.resolve(__dirname,'../.local/grid-traversal');
const cases=JSON.parse(fs.readFileSync(path.join(dir,'tests.json'),'utf8'));
assert.equal(cases.length,16);
async function run(){
 const rows=[],runs=[];
 for(const reverse of [false,true])for(const {id,mode,single,rtl,dark,plain,staticHeader,steps} of cases){
  assert.equal(steps.filter(s=>s.focus==="next").length,plain?2:4);
  const ui=new Probe({mode,single,rtl,dark,plain,static_header:staticHeader,traversal:true});
  const run={mode,single,rtl,dark,plain,staticHeader,steps:[],trace:[]};
  runs.push(run);
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  for(const [i,s] of steps.entries()){
   const key=reverse&&s.key==='Shift+Tab'?'Backtab':s.key;
   const click=key==='Next'||key==='Previous';
   if(click){
    for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x:key==='Next'?45:190,y:201},button:'left'});
   }
   const keys=key==='base'||click?[]:key.split('+').map(k=>ui['k'+k]);
   assert(keys.every(Boolean),key);
   run.steps.push(click?key:keys.slice());
   if(keys.length){
    for(const text of keys)send({type:'key-pressed',text});
    for(const text of keys.reverse())send({type:'key-released',text});
   }
   await new Promise(resolve=>setTimeout(resolve,25));
   rows.push({id,i,key,reverse,actual:ui.traversal_state,expected:(s.focus==='next'?'next/':s.focus==='previous'?'previous/':'')+[s.row,s.col,s.state].join('/')});
   run.trace.push(rows.at(-1).expected);
  }
 }
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(rows,null,2));
 const errors=rows.filter(r=>r.actual!==r.expected);
 console.log(rows.length,'states',errors.length,'errors',errors.slice(0,3));
 assert.equal(rows.length,928);
 assert.equal(errors.length,0);
 if(process.argv.includes('--native'))require('./compiled-form.cjs')('grid-traversal',runs);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
