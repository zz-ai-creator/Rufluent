const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const utf8=require('../tools/utf8.cjs'),{dir,scale}=require('./slider-scale.cjs');
const all=process.argv.includes('--all');
const files={};
for(const percent of all?[100,125,150,175,200]:[scale*100]){
 const folder=path.resolve(__dirname,'../.local/slider'+(percent===100?'':'-'+percent));
 const frames=files[percent]={};
 const cases=utf8.json(path.join(folder,'tests.json'));
 assert.equal(cases.length,18);
 for(const c of cases){
  assert.equal(c.scale??1,percent/100);
  for(const name of Object.keys(c.frames)){
   const frame=frames[c.id+'-'+name]={};
   for(const engine of ['react','native']){
    const image=fs.readFileSync(path.join(folder,engine+'-'+c.id+'-'+name+'.png'));
    assert.equal(image.readUInt32BE(16),640*percent/100);
    assert.equal(image.readUInt32BE(20),336*percent/100);
    frame[engine]=image.toString('base64');
   }
  }
 }
 const seen=new Set();
 for(const line of utf8.read(path.join(folder,'scores.csv')).trim().split(/\r?\n/).slice(1)){
  const [id,name,index,slot,mae]=line.split(',');
  assert(['root','rail','thumb'].includes(slot)&&Number(index)>=0&&Number(index)<16);
  const frame=frames[id+'-'+name];
  assert(frame&&Number.isFinite(+mae));
  seen.add([id,name,index,slot].join());
  frame[slot]=Math.max(frame[slot]??0,+mae);
 }
 assert.equal(Object.keys(frames).length,108);
 assert.equal(seen.size,5184);
}
const html=utf8.read(path.join(__dirname,'slider-proof.html'));
fs.writeFileSync(path.join(dir,all?'comparison-all.html':'comparison.html'),html.replace('/*SCREENS*/',JSON.stringify(files)),'utf8');
