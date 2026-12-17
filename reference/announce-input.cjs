const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/announce');
const Probe=slint.loadFile(path.resolve(__dirname,'../gallery/only-announce.slint'),{style:'fluent',quiet:true}).Announcements;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const report=[];
 for(const c of vmUtf8.json(path.join(dir,'tests.json'))){
  const actual=[],live=[],times=[];
  const ui=new Probe({batch:c.batch});
  ui.delivered=(s,h)=>{actual.push([s,h]);times.push(Date.now())};
  const read=()=>{if(ui.sequence>live.length){assert.equal(ui.sequence,live.length+1);live.push([ui.current,ui.urgent])}};
  async function until(check){
   const start=Date.now();
   while(!check()){assert(Date.now()-start<2500,'timeout '+JSON.stringify(actual));await wait(8);read()}
  }
  for(const [i,g] of c.groups.entries()){
   for(const m of g)ui.send(m.message,!!m.alert,!!m.polite,m.priority??0,'priority' in m,m.batchId??'');
   read();
   if(c.batch)await until(()=>actual.length===i+1);
  }
  await until(()=>live.length===c.expected.length);
  if(c.batch)await until(()=>ui.current==='');
  const intervals=times.slice(1).map((v,i)=>v-times[i]);
  report.push({batch:c.batch,actual,live,intervals,clearedAfter:c.batch?Date.now()-times.at(-1):null});
  console.log(c.batch,actual.length,live.length,intervals);
  assert.deepEqual(actual,c.expected);assert.deepEqual(live,c.expected);
  if(c.batch)assert(intervals.every(t=>t>=475&&t<700));
 }
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(report,null,2));
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
