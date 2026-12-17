const utf8=require('../tools/utf8.cjs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../verify/list-replace.slint');
const source=utf8.read(file).replace('inherits Window {','inherits Window {out property<string> enter:Key.Return;out property<string> tab:Key.Tab;out property<string> down:Key.DownArrow;out property<string> right:Key.RightArrow;');
const {ReplaceList}=slint.loadSource(source,file,{style:'fluent'});
const tests=JSON.parse(utf8.read(path.resolve(__dirname,'../.local/list-actions/replace.json')));
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const labels=['Edit','Copy','Delete'];
const rows=(order,buttons,disabled)=>order.map(i=>({text:String(i),value:String(i),selected:i===2,
  actions:buttons.map(j=>({id:String(j),label:labels[j],disabled:j===disabled||(i===1&&j===1)}))}));
async function run(){
 assert.equal(tests.length,12);
 let count=0;
 for(const c of tests){
   let order=[0,1,2,3,4],buttons=[0,1,2];
   const ui=new ReplaceList();
   ui.mode=c.mode;
   ui.records=rows(order,buttons);
   ui.initialize();
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   await wait(70);
   for(const s of c.steps){
     if(typeof s.op!=='string'){
       const next=Array.isArray(s.op)?s.op:(s.op.order??order);
       ui.positions=order.map(i=>next.indexOf(i));
       order=next;
       buttons=s.op.buttons??buttons;
       ui.records=rows(order,buttons,s.op.disabled);
       ui.apply();
     }else{
       const text=ui[{Enter:'enter',Tab:'tab',ArrowDown:'down',ArrowRight:'right'}[s.op]];
       for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
     }
     await wait(70);
     const selected=order.filter((_,i)=>ui.selected(i)).map(String);
     assert.equal(ui.ring,s.ring,JSON.stringify([c.mode,c.action,s.op]));
     assert.equal(ui.clicked,s.clicked);
     assert.deepEqual([ui.cursor,ui.button,selected],[s.focus,buttons.indexOf(labels.indexOf(s.button)),s.selected],JSON.stringify([c.mode,c.action,s.op]));
     count++;
   }
 }
 assert.equal(count,123);
 console.log(count,'list replacement steps passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
