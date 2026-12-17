const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const dir=path.resolve(__dirname,'../.local/combo-load');
fs.mkdirSync(dir,{recursive:true});
const n=Number(process.argv[2]);
const repeat=process.argv.includes('--repeat')?3:1;
if(!n){
 const results=[];
 for(let round=0;round<repeat;round++)for(const size of [64,256,1024]){
  const raw=execFileSync(process.execPath,['--expose-gc',__filename,String(size),...(process.argv.includes('--verify')?['--verify']:[])],{windowsHide:true,timeout:30000,encoding:'utf8'});
  results.push(JSON.parse(raw));console.log(raw.trim());
 }
 fs.writeFileSync(path.join(dir,process.argv.includes('--verify')?'verify.json':repeat===1?'result.json':'repeat.json'),JSON.stringify(results,null,2));
 if(repeat===3)for(const rows of [64,256,1024]){
  const runs=results.filter(r=>r.rows===rows);
  const median=Object.fromEntries(Object.keys(runs[0]).map(k=>[k,runs.map(r=>r[k]).sort((a,b)=>a-b)[1]]));
  console.log('median',JSON.stringify(median));
 }
}else{
 process.env.SLINT_BACKEND='winit-skia-software';
 process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui');
 const {Probe}=slint.loadSource(`
  import { RFluentDropdown, ListOption } from "../base/combobox.slint";
  export component Probe inherits Window {
   width:320px; height:130px;
   in property<[ListOption]> rows;
   out property<string> summary: box.value;
   out property<string> trace;
   public function commit(i:int) { box.select(i); }
   public function picked(i:int) -> bool { return box.checked(i); }
   box := RFluentDropdown {
    width:280px; x:20px; y:20px;
    items:root.rows; multiselect:true; value-selection:true;
    option-select(i,v,on) => { root.trace += v + (on ? "+" : "-"); }
   }
  }`,path.resolve(__dirname,'combo-load.slint'),{quiet:true,style:'fluent'});
 const ui=new Probe(),wait=ms=>new Promise(r=>setTimeout(r,ms));
 const rss=()=>process.memoryUsage.rss()/1048576;
 const round=v=>Math.round(v*100)/100;
 function list(size,version){
  return new slint.ArrayModel(Array.from({length:size},(_,i)=>({value:String(i),text:version+'-'+i,group:'',selected:false,disabled:false})));
 }
 async function expect(text){
  const start=performance.now();
  while(ui.summary!==text&&performance.now()-start<12000)await wait(3);
  assert.equal(ui.summary,text);
 }
 async function run(){
  ui.show();await wait(120);
  ui.rows=list(8,0);await wait(100);ui.commit(0);await expect('0-0');ui.commit(0);await expect('');
  global.gc();await wait(100);
  const before=rss(),cpu=process.cpuUsage(),cost=[],intervals=[];
  let peak=before,last=performance.now();
  const start=last;
  for(let k=1;k<=60;k++){
   const next=list(n,k);
   const t=performance.now();ui.rows=next;cost.push(performance.now()-t);
   await wait(16);
   const now=performance.now();intervals.push(now-last);last=now;
   peak=Math.max(peak,rss());
  }
  const commit=performance.now();
  ui.commit(n-1);assert.ok(ui.picked(n-1));
  await expect('60-'+(n-1));
  const settled=performance.now()-commit;
  const second=performance.now();
  ui.commit(0);
  await expect('60-0, 60-'+(n-1));
  const pair=performance.now()-second;
  const usage=process.cpuUsage(cpu);
  peak=Math.max(peak,rss());
  assert.equal(ui.trace,'0+0-'+(n-1)+'+0+');
  if(process.argv.includes("--verify")){
   await wait(1000);
   const selected=[0,n-1];
   const expected=()=>selected.map(i=>'60-'+i).join(', ');
   // Exercise both sides of the bounded projection and a stale row hint.
   for(const i of [9,4,7,3,1,6,5]){
    ui.commit(i);selected.push(i);selected.sort((a,b)=>a-b);
    await expect(expected());
   }
   ui.commit(4);selected.splice(selected.indexOf(4),1);await expect(expected());
   const snapshot=ui.rows;
   const reversed=new slint.ArrayModel(Array.from({length:n},(_,i)=>snapshot.rowData(n-1-i)));
   ui.rows=reversed;await wait(25);
   ui.commit(n-1-3);selected.splice(selected.indexOf(3),1);await expect(expected());
   assert.equal(ui.picked(n-1-3),false);
  }
  ui.rows=list(0,0);await wait(250);global.gc();await wait(100);
  const p95=a=>round(a.sort((a,b)=>a-b)[Math.ceil(a.length*.95)-1]);
  console.log(JSON.stringify({rows:n,updates:60,hz:round(60000/(commit-start)),setP95ms:p95(cost),intervalP95ms:p95(intervals),summaryMs:round(settled),pairMs:round(pair),cpuMs:round((usage.user+usage.system)/1000),baseMiB:round(before),peakDeltaMiB:round(peak-before),afterClearDeltaMiB:round(rss()-before)}));
 }
 slint.runEventLoop({quitOnLastWindowClosed:false});
 run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
}
