const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const exec=require('node:child_process').execFileSync;
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),layout=require('../tools/text-layout.cjs')(slint);
const {RTextMeasure}=slint.loadFile(path.resolve(__dirname,'../host/text-measure.slint'),{style:'fluent',quiet:true});
const metric=new RTextMeasure();
const local=path.resolve(__dirname,'../.local');
function rust(rows){
 const input=rows.map(({text,lang="",column,size=14,leading=20,weight=400,italic=false})=>{
  Object.assign(metric,{sizepx:size,leading,weight,italic,column});
  const latin=new Set((text.match(/[!-~]+/g)||[]).flatMap(word=>[word,...word.split(/(?<=[A-Za-z]-)(?=[A-Za-z])/)]));
  const widths=Array.from(latin,word=>{
   metric.word=word;
   return word+'='+metric.advance;
  });
  return [text,lang,column,size,leading,metric.space,...widths].join('\t');
 }).join('\n')+'\n';
 const stdout=exec(path.join(local,'text-host.exe'),[],{input,encoding:'utf8',maxBuffer:8*1024*1024});
 const results=stdout.trimEnd().split(/\r?\n/).map(line=>JSON.parse(line));
 assert.equal(results.length,rows.length);
 return results;
}
const samples=[];
for(const text of ['','Plain','東京','한글 A','A かな B','X "首" 字','ABC🙂','設計 2026','2026 设计','A𠀀 B','Mix한글東京 设计','x   y 设计','C:\\Files 文字','a+b=c 設計','Design-system 设计','  Studio   東京  ','Workspace 设计','File-name  東京 42','Workspace','International team','Design-system UI','  Save   project  ','東京、京都。','設計（東京）','北京，上海。','東京「京都」 UI'])
 for(const column of [0,54,110,220])for(const size of [12,14,16])
 samples.push({text,column,size,leading:size+6,weight:size===16?600:400,italic:size===12});
const out=rust(samples);
samples.forEach(({text,column,size,leading,weight,italic},i)=>{
 const {runs,flow,boxes}=layout(text,{width:column,fontSize:size,lineHeight:leading,fontWeight:weight,italic});
 assert.deepEqual(out[i],{runs,flow,boxes});
});
console.log('Rust model cases',out.length);
for(const group of ['','-edges','-latin','-punct'])for(const suffix of ['','-center','-right']){
 const dir=path.join(local,'text-flow'+group+suffix);
 const {entries}=JSON.parse(fs.readFileSync(path.join(dir,'data.json'),'utf8'));
 const models=rust(entries);
 const data=entries.map(({text,column,lang},i)=>({text,column,lang,...models[i]}));
 data.forEach((row,i)=>assert.deepEqual(row,entries[i]));
 fs.writeFileSync(path.join(dir,'rust.json'),JSON.stringify({entries:data}));
 exec(process.env.SLINT_VIEWER||path.join(local,'bin/slint-viewer.exe'),
  ['--edition','1.19','--style','fluent','--backend','winit-skia-software','--load-data','rust.json','--screenshot','rust.png','dynamic.slint'],{cwd:dir});
 exec('python',[path.resolve(__dirname,'text-flow.py'),'rust'],{cwd:dir,stdio:'inherit'});
}
