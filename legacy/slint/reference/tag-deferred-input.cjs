const utf8=require('../tools/utf8.cjs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-tag-mixed.slint');
const keys={Tab:'Tab',Enter:'Return',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',Delete:'Delete',Space:'Space',Home:'Home',End:'End',Backspace:'Backspace'};
const fields=Object.entries(keys).map(([name,key])=>'out property<string> k'+name+':Key.'+key+';').join(' ');
const source=utf8.read(file).replace('inherits Window {','inherits Window {'+fields+' in property <[TagEntry]> records;')
 .replace(/items:\s*\[[^;]+;/,'items: root.records;').replace('self.items.remove(self.index);','');
const {MixedTags}=slint.loadSource(source,file,{style:'fluent'});
const tests=JSON.parse(utf8.read(path.resolve(__dirname,'../.local/tag-mixed/deferred.json')));
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const rows=order=>Array.from(order,value=>({value,text:value,disabled:value==='d'||/[A-Z]/.test(value),
 kind:({a:'display',b:'dismiss',c:'split',d:'dismiss',e:'primary',f:'split',g:'dismiss'})[value]??"dismiss"}));
async function run(){
 assert.equal(tests.length,2);
 let count=0;
 for(const inplace of [false,true])for(const c of tests){
   const ui=new MixedTags();
   ui.rtl=c.rtl;
   const model=new slint.ArrayModel(rows('abcdefg'));
   ui.records=inplace?model:rows('abcdefg');
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   await wait(80);
   for(const s of c.steps){
     if(s.key.startsWith('=')){
       const next=rows(s.key.slice(1));
       if(!inplace)ui.records=next;
       else{
         if(next.length<model.rowCount())model.remove(next.length,model.rowCount()-next.length);
         next.forEach((r,i)=>i<model.rowCount()?model.setRowData(i,r):model.push(r));
       }
     }else{
       const text=ui['k'+s.key];
       for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
     }
     await wait(45);
     assert.deepEqual([ui.cursor,ui.events],[s.focus,s.events],JSON.stringify([count,s.key,inplace]));
     count++;
   }
 }
 assert.equal(count,176);
 // Dispatch in one event-loop turn so the timer cannot finish before the click.
 for(const rtl of [false,true]){
   const ui=new MixedTags();
   ui.rtl=rtl;
   ui.records=rows('eABCDEFGHIJKLMNOPQRSTf');
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   await wait(80);
   for(const text of [ui.kTab,rtl?ui.kArrowLeft:ui.kArrowRight]){
     for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
   }
   assert.equal(ui.cursor,'e');
   for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
     ui.window.dispatchEvent({type,position:{x:rtl?706:34,y:36},button:'left'});
   }
   await wait(80);
   assert.deepEqual([ui.cursor,ui.events],['e','+e']);
 }
 console.log('2 interrupted keyboard searches passed');
 console.log(count,'deferred tag steps passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
