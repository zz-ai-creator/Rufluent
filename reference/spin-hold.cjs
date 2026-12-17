const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/spin-hold');
fs.mkdirSync(dir,{recursive:true});
const cases=[
 [2,0,220],[2,0,430],[2,0,680,true],[2,0,1700],[5,1,790],[0,0,640],[3,0,690],[4,0,600],[7,1,600],
 [3,0,640,false,9],[2,0,640,false,2],[2,0,430,false,0.5],[2,0,430,false,1],
 [3,1,640,false,50,7],[2,1,640,false,50,0],[2,1,430,false,50,1]
];
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function react(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'spin-value.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const results=[];
 try{
 for(const [index,button,hold,leave,upper=50,lower=-2] of cases){
  const page=await browser.newPage({viewport:{width:420,height:252}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  await page.evaluate(({upper,lower})=>{show({dark:false,rtl:false,upper,lower});window.times=[];events.push=v=>times.push([performance.now(),v])},{upper,lower});
  const b=await page.locator('.fui-SpinButton').nth(index).locator('button').nth(button).boundingBox();
  const position={x:b.x+b.width/2,y:b.y+b.height/2};
  await page.mouse.move(position.x,position.y);
  await page.mouse.down();await wait(hold);
  if(leave){await page.mouse.move(3,3);await wait(340)}
  await page.mouse.up();
  const released=await page.evaluate(()=>times.length);
  await wait(330);
  const data=await page.evaluate(i=>({events:times.map(([t,v])=>[Math.round(t-times[0][0]),v]),text:document.querySelectorAll('input')[i].value}),index);
  // A browser-disabled button can lose mouseup. Keep the tail as separate
  // evidence and compare the held portion. Native release must always cancel.
  data.afterRelease=data.events.splice(released);
  if(data.afterRelease.length){
   assert.equal(index,2);
   const bound=button?lower:upper;
   assert.ok([2,0.5,0].includes(bound));
   for(const [,v] of data.afterRelease)assert.equal(v,'2='+bound);
   console.log('React disabled-button tail',bound,data.afterRelease.length);
  }
  results.push({index,button,hold,leave,upper,lower,position,...data});
  await page.close();
 }
 fs.writeFileSync(path.join(dir,'react.json'),JSON.stringify(results,null,2));
 }finally{await browser.close()}
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-spin-value.slint');
 const source=vmUtf8.read(file).replace('private property <string> log;', 'private property <string> log; callback observe(string); out property <string> status: root.title;').replace('value-requested(v) => {','value-requested(v) => {root.observe(i+"="+v);');
 const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).SpinValueGallery;
 const results=[],refs=vmUtf8.json(path.join(dir,'react.json'));
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
 for(const {index,hold,leave,upper,lower,position,events:expected,text} of refs){
  const events=[];let start;
  const ui=new Probe({upper,lower,observe:v=>{const t=performance.now();start??=t;events.push([Math.round(t-start),v])}});
  const send=(type,pos=position)=>ui.window.dispatchEvent({type,position:pos,button:'left'});
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  send('pointer-moved');await wait(60);send('pointer-pressed');await wait(hold);
  if(leave){send('pointer-moved',{x:3,y:3});await wait(340)}
  send('pointer-released',leave?{x:3,y:3}:position);
  const released=events.length;await wait(330);assert.equal(events.length,released);
  const actual=ui.status.split('#')[1].split('|')[index];
  results.push({index,hold,events,actual});
  console.log(index,hold,expected.length,events.length,text,actual,expected.slice(0,14).map(e=>e[0]).join(),events.slice(0,14).map(e=>e[0]).join());
 }
 fs.writeFileSync(path.join(dir,'native.json'),JSON.stringify(results,null,2));
 assert.equal(refs.length,cases.length);
 for(const [i,{events,actual,hold,index}] of results.entries()){
  const {events:expected,text}=refs[i];
  const [target,button,duration,leave=false,upper=50,lower=-2]=cases[i];
  assert.deepEqual([index,refs[i].button,hold,!!refs[i].leave,refs[i].upper,refs[i].lower],
    [target,button,duration,leave,upper,lower]);
  if(hold===1700){
   // Compare the high-frequency tail by cadence, not exact OS scheduling.
   for(const seq of [expected,events]){
    assert.ok(seq.length>=50);
    seq.forEach(([t,v],j)=>assert.equal(v,'2='+(1+(j+1)*0.5)));
    const mean=(seq.at(-1)[0]-seq[20][0])/(seq.length-21);
    assert.ok(mean>=3.8&&mean<=6.5,'tail ms '+mean);
   }
   assert.equal(actual,events.at(-1)[1].split('=')[1]);
   assert.equal(text,expected.at(-1)[1].split('=')[1]);
  }else{
   assert.equal(actual,text);
   assert.deepEqual(events.map(e=>e[1]),expected.map(e=>e[1]));
  }
  for(let j=0;j<Math.min(events.length,expected.length,20);j++)
   assert.ok(Math.abs(events[j][0]-expected[j][0])<50,'timing '+i+' '+j);
 }
 }finally{slint.quitEventLoop()}
}
(async()=>{if(!process.argv.includes('--replay'))await react();await native()})().catch(e=>{console.error(e);process.exitCode=1});
