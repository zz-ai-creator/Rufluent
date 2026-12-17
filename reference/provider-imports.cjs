const vmUtf8=require('../tools/utf8.cjs');
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {spawn}=require('node:child_process'),{setTimeout:wait}=require('node:timers/promises');
const generator=require.resolve('../tools/provider.cjs'),{build}=require(generator);
const slint=require('slint-ui');
const dir=fs.mkdtempSync(path.resolve(__dirname,'../.local/provider-test-'));
const file=name=>path.join(dir,name+'.slint'),src=name=>file(name)+'.in';
const save=(name,text)=>fs.writeFileSync(src(name),text);
const read=name=>vmUtf8.read(file(name));
async function until(predicate){
 const end=Date.now()+4000;
 while(!predicate()){assert(Date.now()<end,'watch timeout');await wait(20)}
}
async function main(){
 const leaf='import { RBody1 } from "../../base/typography.slint";\nexport component Leaf inherits Rectangle { caption := RBody1 { text:"Before"; } out property <int> color-id:caption.theme-index; out property <bool> direction: caption.rtl; }';
 save('leaf_one',leaf);
 save('middle','import { Leaf as Cell } from "./leaf_one.slint";\nexport component Wrap inherits Rectangle { cell := Cell {} out property <int> seen:cell.color-id; out property <bool> dir:cell.direction; }');
 save('test','import { Wrap } from "./middle.slint";\nimport { RFluentProvider } from "../../base/provider.slint";\nexport component Test inherits Window { in property <int> scheme; in property <bool> reverse; RFluentProvider { theme-index:root.scheme; rtl:root.reverse; card := Wrap {} } out property <int> seen:card.seen; out property <bool> dir:card.dir; }');
 const entry=src('test');
 assert.deepEqual(build(entry),['leaf_one','middle','test'].map(file));
 assert.deepEqual(build(entry),[]);
 const module=slint.loadSource(read('test'),file('test'),{style:'fluent',quiet:true});
 const w=new module.Test();
 for(const scheme of [1,3,6,0,2,4,5,-1]){
  w.scheme=scheme;w.reverse=!w.reverse;
  assert.deepEqual([w.seen,w.dir],[scheme,w.reverse]);
 }
 save('leaf_one',leaf.replace('Before','After'));
 assert.throws(()=>build(entry,{check:true}),/leaf_one.slint is stale/);
 assert.deepEqual(build(entry),[file('leaf_one')]);
 save('loop','import { Loop } from "./loop.slint";');
 assert.throws(()=>build(src('loop')),/Cyclic/);
 save('hand',leaf);fs.writeFileSync(file('hand'),'// original');
 assert.throws(()=>build(src('hand')),/handwritten/);
 assert.equal(read('hand'),'// original');
 const child=spawn(process.execPath,[generator,entry,'--watch'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
 let log='';child.stderr.on('data',data=>log+=data);
 try{
  save('leaf_one',leaf.replace('Before','Ready'));
  await until(()=>read('leaf_one').includes('Ready'));
  save('leaf_one',leaf+' {');
  await until(()=>log.includes('Unclosed Slint block'));
  assert(read('leaf_one').includes('Ready'));
  const start=performance.now();
  save('leaf_one',leaf.replace('Before','Recovered'));
  await until(()=>read('leaf_one').includes('Recovered'));
  console.log('Child save to regenerated source after error:',Math.round(performance.now()-start),'ms');
  save('leaf_two',leaf.replace('Before','Replacement'));
  save('middle',vmUtf8.read(src('middle')).replace('leaf_one','leaf_two'));
  await until(()=>read('middle').includes('leaf_two'));
  save('leaf_two',leaf.replace('Before','Watching'));
  await until(()=>read('leaf_two').includes('Watching'));
  build(entry,{check:true});
  console.log('Three-level native inheritance, incremental writes, stale checks, cycle, overwrite, recovery and dependency switch passed');
 }finally{child.kill()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
