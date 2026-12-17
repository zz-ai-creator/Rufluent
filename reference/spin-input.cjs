const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/spin-themes');
const file=path.resolve(__dirname,'../gallery/only-spin.slint');
const keys={Tab:'Tab',ArrowUp:'UpArrow',ArrowDown:'DownArrow',PageUp:'PageUp',PageDown:'PageDown',End:'End',Home:'Home',Enter:'Return',Escape:'Escape'};
const source=vmUtf8.read(file)
 .replace('private property <string> log;', 'out property <string> log; in property <int> tick; callback observe(int,string);'+
  Object.entries(keys).map(([k,v])=>'out property <string> k'+k+': Key.'+v+';').join('\n'))
 .replace('theme-index: root.scheme;', 'theme-index: root.scheme; private property <int> probe-tick: root.tick; changed probe-tick => { root.observe(i,self.text); }');
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).SpinGallery;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const cases=vmUtf8.json(path.join(dir,'tests.json')),report=[];
 assert.equal(new Set(cases.map(c=>[c.scheme,c.rtl].join())).size,18);
 for(const c of cases){
  let ui,values;
  const send=e=>ui.window.dispatchEvent(e);
  for(const [i,s] of c.steps.entries()){
   if(i===0||i===19){
    values=[];
    ui=new Probe({scheme:c.scheme,rtl:c.rtl,observe:(index,v)=>{values[index]=v}});
    send({type:'window-active-changed',active:true});
    send({type:'pointer-moved',position:{x:1,y:1}});
    await wait(45);
   }
   if(s.key.startsWith('click')){
    const [,x,y,w,h]=c.boxes[Number(s.key.slice(5))][2],position={x:x+w/2,y:y+h/2};
    send({type:'pointer-moved',position});
    for(const type of ['pointer-pressed','pointer-released'])send({type,position,button:'left'});
   }else{
    const text=keys[s.key]?ui['k'+s.key]:s.key;
    for(const type of ['key-pressed','key-released'])send({type,text});
   }
   ui.tick=i+1;
   await wait(30);
   report.push({id:c.id,i,key:s.key,actual:[ui.log,[...values]],expected:[s.log,s.values]});
  }
 }
 fs.writeFileSync(path.join(dir,'input.json'),JSON.stringify(report));
 const errors=report.filter(r=>JSON.stringify(r.actual)!==JSON.stringify(r.expected));
 console.log(report.length,'steps',errors.length,'errors',errors.slice(0,1));
 assert.equal(report.length,486);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
