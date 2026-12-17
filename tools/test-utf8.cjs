const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const utf8=require('./utf8.cjs'),dir=path.resolve(__dirname,'../.local/encoding');
const file=path.join(dir,'多语菜单.json'),bad=path.join(dir,'截断.txt');
const data=utf8.json(file);
assert.deepEqual(data,{label:'夜航 ひかり 안녕 😀',menu:'✓ 保存'});
assert.throws(()=>utf8.read(bad),err=>err.message.includes(bad));
const bytes=Buffer.from(data.label,'utf8');
for(let i=0;i<=bytes.length;i++){
 const decoder=new TextDecoder('utf-8',{fatal:true});
 assert.equal(decoder.decode(bytes.subarray(0,i),{stream:true})+decoder.decode(bytes.subarray(i)),data.label);
}
fs.writeFileSync(path.join(dir,'node.txt'),data.label,'utf8');
console.log('UTF-8 split points verified',bytes.length+1);
async function verifyLines(){
 const packet=Buffer.from(data.label+'\r\n'+data.menu+'\n'+data.label,'utf8');
 for(let i=0;i<=packet.length;i++){
  const actual=[];
  for await(const line of utf8.lines([packet.subarray(0,i),packet.subarray(i)]))actual.push(line);
  assert.deepEqual(actual,[data.label,data.menu,data.label]);
 }
 for(const hex of ['f09f98','ff','c0af','eda080']){
  await assert.rejects(utf8.lines([Buffer.from(hex,'hex')],'probe').next(),/Invalid UTF-8 in probe/);
 }
 console.log('UTF-8 line splits verified',packet.length+1);
}
verifyLines().catch(error=>{console.error(error);process.exitCode=1});
