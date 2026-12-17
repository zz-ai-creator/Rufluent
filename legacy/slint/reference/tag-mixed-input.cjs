const utf8=require('../tools/utf8.cjs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-tag-mixed.slint');
const keys={Tab:'Tab',Enter:'Return',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow',Delete:'Delete',Space:'Space',Home:'Home',End:'End',Backspace:'Backspace'};
const fields=Object.entries(keys).map(([name,key])=>'out property<string> k'+name+':Key.'+key+';').join(' ');
const source=utf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const {MixedTags}=slint.loadSource(source,file,{style:'fluent'});
const tests=JSON.parse(utf8.read(path.resolve(__dirname,'../.local/tag-mixed/tests.json')));
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 assert.equal(tests.length,4);
 let count=0;
 for(const c of tests){
   const ui=new MixedTags();
   ui.rtl=c.rtl;
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   await wait(80);
   for(const s of c.steps){
     if(c.mouse){
       const [x,y]=s.point;
       for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
         ui.window.dispatchEvent({type,position:{x,y},button:'left'});
         await wait(10);
       }
     }else{
       const text=ui['k'+s.key];
       for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
     }
     await wait(45);
     assert.deepEqual([ui.cursor,ui.events,ui.count],[s.focus,s.events,s.parts.filter(x=>x.length===1).length],JSON.stringify([count,s.key]));
     assert(ui.extent>0);
     count++;
   }
 }
 assert.equal(count,70);
 console.log(count,'mixed tag steps passed');
 if(!process.argv.includes('--groups'))return;
 const groupFile=path.resolve(__dirname,'../gallery/only-tag-group.slint');
 const groupSource=utf8.read(groupFile).replace('inherits Window {','inherits Window {'+fields)
   .replace('private property <string> part','out property <string> part')
   .replace('private property <string> events','out property <string> events');
 const {Tags}=slint.loadSource(groupSource,groupFile,{style:'fluent'});
 const groups=JSON.parse(utf8.read(path.resolve(__dirname,'../.local/tag-group/tests.json')));
 assert.equal(groups.length,12);
 let checked=0;
 for(const c of groups){
   const ui=new Tags();
   ui.rtl=c.rtl;ui.dark=c.dark;ui.circular=c.circular;
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   await wait(80);
   for(const s of c.steps){
     if(s.point){
       const [x,y]=s.point;
       for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
         ui.window.dispatchEvent({type,position:{x,y},button:'left'});
         await wait(10);
       }
     }else{
       const text=ui['k'+s.key];
       for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
     }
     await wait(45);
     assert.deepEqual([ui.part,ui.events],[s.part??'',s.events],JSON.stringify([c.id,s.key]));
     checked++;
   }
 }
 assert.equal(checked,100);
 console.log(checked,'uniform tag steps passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
