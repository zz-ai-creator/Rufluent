const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const themed=process.argv.includes('--themes');
async function test(name){
 const file=path.resolve(__dirname,'../gallery/only-'+name+'.slint');
 const source=vmUtf8.read(file).replace('inherits Window {',`inherits Window {
  out property <string> status: root.title;
  out property <string> tab-key: Key.Tab;
  out property <string> enter-key: Key.Return;`);
 const action=name==='card-action',Probe=slint.loadSource(source,file,{style:'fluent',quiet:true})[action?'CardActions':'CardGallery'];
 const dir=path.resolve(__dirname,'../.local',name+(themed?'-input':'')),report=[];
 const cases=vmUtf8.json(path.join(dir,'tests.json'));
 assert.equal(new Set(cases.map(c=>[themed?c.scheme:c.dark,c.rtl].join())).size,themed?18:4);
 for(const c of cases){
  const ui=new Probe({scheme:c.scheme??-1,dark:c.dark,rtl:c.rtl});
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  send({type:'pointer-moved',position:{x:2,y:2}});
  await wait(65);
  for(const [i,s] of c.steps.entries()){
   const text={Enter:ui.enter_key,Tab:ui.tab_key,Space:' '}[s.key];
   if(text){
    for(const type of ['key-pressed','key-released'])send({type,text});
   }else{
    assert.match(s.key,/^(footer|(?:float|click)\d+)$/);
    const footer=s.key==='footer',floating=s.key.startsWith('float');
    const [,x,y]=c.boxes[footer?0:Number(s.key.slice(5))][footer?4:floating?1:0];
    const position={x:x+(footer?32:floating?12:40),y:y+(footer||floating?12:40)};
    send({type:'pointer-moved',position});
    for(const type of ['pointer-pressed','pointer-released'])send({type,position,button:'left'});
   }
   await wait(35);
   const mask=s.selected.reduce((bits,j)=>bits|(1<<j),0);
   let expected='Card/'+s.log+'/'+mask;
   if(action)expected+='/'+(s.focus?s.focus.split(' ')[1]:-1)+'/'+(mask&1?c.heights.join('-'):c.boxes.map(b=>b[0][4]).join('-'));
   report.push({id:c.id,i,key:s.key,actual:ui.status,expected});
  }
 }
 fs.writeFileSync(path.join(dir,'input.json'),JSON.stringify(report,null,2));
 const errors=report.filter(r=>r.expected!==r.actual);
 console.log(name,report.length,'steps',errors.length,'errors',errors.slice(0,2));
 assert.equal(report.length,themed?234:52);
 return errors.length;
}
slint.runEventLoop({quitOnLastWindowClosed:false});
(async()=>assert.equal(await test('card')+await test('card-action'),0))()
 .catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
