const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-grid-virtual.slint');
const keys=['Tab','DownArrow','UpArrow','End','Home','Control','Space'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const source=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+keys);
const ui=new (slint.loadSource(source,file,{style:'fluent',quiet:true}).GridWindow)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),send=e=>ui.window.dispatchEvent(e);
const rss=()=>Math.round(process.memoryUsage.rss()/10485.76)/100;
async function key(k,control=false){
 send({type:'window-active-changed',active:true});
 if(control)send({type:'key-pressed',text:ui.kControl});
 for(const type of ['key-pressed','key-released'])send({type,text:ui['k'+k]});
 if(control)send({type:'key-released',text:ui.kControl});
 await wait(65);
}
async function click(x,y){
 send({type:'window-active-changed',active:true});
 for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
  send({type,position:{x,y},button:'left'});await wait(35);
 }
}
let reads=0;
class Rows extends slint.Model{
 constructor(n=0){super();this.n=n}
 rowCount(){return this.n}
 rowData(i){
  reads++;
  if(i<0||i>=this.n)return undefined;
  return {id:'r'+i,cells:[{text:'File '+i},{text:'Owner'},{text:'Active'}]};
 }
 load(n){this.n=n;this.notifyReset()}
 shrink(n){const old=this.n;this.n=n;this.notifyRowRemoved(n,old-n)}
}
async function run(){
 await wait(450);
 if(process.argv[2]==='mixed'){
  const fixtures=vmUtf8.json(require('node:path').resolve(__dirname,'../.local/grid-virtual/tests.json')).filter(t=>t.details&&t.start===0);
  assert.equal(fixtures.length,18);
  ui.details=true;
  for(const {scheme,rtl,size,metrics:[,y,,tops]} of fixtures){
   Object.assign(ui,{scheme,rtl,size});
   await wait(90);
   ui.jump(7);await wait(60);
   assert.equal(ui.scroll,tops[7]);assert.equal(ui.first,7);
   await click(150,y+12);assert.equal(ui.last,'file-8');
   await key('End',true);assert.equal(ui.cursor,24);
   assert.equal(ui.scroll,tops[23]+tops[23]-tops[22]-(420-y));
   assert.equal(ui.first,tops.findLastIndex(t=>t<=ui.scroll));
   await key('Space');assert.equal(ui.last,'file-24');
   await key('Home',true);await key('DownArrow');assert.equal(ui.scroll,0);
  }
  console.log('18 mixed height keyboard and pointer cases passed');
  return;
 }
 const sizes=[100,1000,5000,50000],stats=[];
 const stable=new Rows();
 const mode=process.argv[2]||'persistent';
 assert(['assign','persistent'].includes(mode));
 if(mode==='persistent')ui.records=stable;
 for(const n of sizes){
  const rows=mode==='assign'?new Rows(n):stable;
  global.gc();await wait(90);
  reads=0;
  const start=performance.now();
  if(mode==='assign')ui.records=rows;else rows.load(n);
  const assignmentReads=reads;
  const publishMs=Math.round((performance.now()-start)*100)/100;
  ui.jump(0);await wait(170);
  const initialReads=reads;
  assert.equal(ui.count,14);
  if(mode==='persistent')assert(initialReads<=28,'Persistent model read beyond viewport');

  const jumpReads=[];
  for(const target of [10,Math.floor(n/2),n-24,2,Math.floor(n/3)]){
   reads=0;

   ui.jump(target);
   await wait(1);
   assert.equal(ui.first,target);
   await wait(65);
   const readCount=reads;
   assert(readCount<=28,'Jump read beyond viewport');
   send({type:'window-active-changed',active:false});await wait(15);
   send({type:'window-active-changed',active:true});await wait(20);
   assert.equal(ui.first,target);

   await click(150,74);assert.equal(ui.last,'r'+target);
   if(ui.cursor<0)send({type:'window-active-changed',active:true});
   assert.equal(ui.cursor,target+1);
   jumpReads.push(readCount);
  }
  global.gc();await wait(100);
  const data={mode,n,publishMs,assignmentReads,initialReads,slots:ui.count,rssMiB:rss(),jumpReads};
  stats.push(data);console.log(data);
  send({type:'window-active-changed',active:true});
  await key('End',true);assert.equal(ui.cursor,n);assert.equal(ui.first,n-9);
  await key('Space');assert.equal(ui.last,'r'+(n-1));
  await key('Home',true);assert.equal(ui.cursor,0);
  await key('DownArrow');assert.equal(ui.first,0);
  ui.jump(n-1);await wait(70);
  rows.shrink(2);await wait(120);
  assert.equal(ui.first,0);assert.equal(ui.count,2);
  rows.shrink(0);await wait(100);assert.equal(ui.count,0);
 }
 const d=path.resolve(__dirname,'../.local/grid-cost');fs.mkdirSync(d,{recursive:true});
 fs.writeFileSync(path.join(d,'virtual-'+mode+'.json'),JSON.stringify(stats,null,2));
}
ui.show();slint.runEventLoop();
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
