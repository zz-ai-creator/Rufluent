const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const slint=require('slint-ui'),{slug,kind}=require('./theme-lib.cjs');
const root=path.resolve(__dirname,'..'),out=path.join(root,'.local');
fs.mkdirSync(out,{recursive:true});
function verify(themes,filename,scoped=false){
 const fields=Object.keys(themes.webLightTheme).filter(k=>kind(k)!=='easing').map(k=>
    'out property <'+kind(k)+'> '+slug(k)+': Scoped.'+slug(k)+'(root.local-index);').join('\n');
 const src=scoped ? 'import { Fluent } from "./fluent.slint"; import { Scoped } from "./scoped.slint"; export { Fluent } export component Audit inherits Window { in property <int> local-index; '+fields+' }' :'import {Fluent} from "./'+path.basename(filename)+'"; export { Fluent } export component Audit inherits Window {}';
 const w=slint.loadSource(src,filename.replace(/fluent.slint$/,'audit.slint'),{style:'fluent',quiet:true});
 const ui=new w.Audit(),f=ui.Fluent;
 const raw=vmUtf8.read(scoped?path.join(root,'tokens/scoped.slint'):filename);
 const results=['theme,token,verification,result'];
 let direct=0,curve=0;
 for(const [i,[name,theme]] of Object.entries(themes).entries()){
  f.scheme=scoped?(i+1)%7:i;
  if(scoped)ui.local_index=i;
  assert.equal(f.index,scoped?(i+1)%7:i);
  for(const [key,v] of Object.entries(theme)){
   const type=kind(key),symbol=slug(key),seen=(scoped?ui:f)[symbol.replaceAll('-','_')];
   if(type==='easing'){
    // Slint 1.19 does not export easing through its foreign language API.
    if(scoped){
     const prefix='function '+symbol+'(index:int) -> easing { return index < 0 || index >= '+Object.keys(themes).length+' ? Fluent.'+symbol+' : ';
     const line=raw.split('\n').find(l=>l.includes(prefix));
     assert(line,symbol);
     const parts=line.split(prefix)[1].split(';')[0].split(' : ');
     let actual=parts.pop();
     for(const part of parts){
      const [condition,token]=part.split(' ? ');
      if(condition.slice(1,-1).split(' || ').includes('index == '+i)){actual=token;break}
     }
     assert.equal(actual,v,name+'.'+key);
    }
    else assert(raw.includes('property <easing> '+symbol+': '+v+';'));
    curve++;results.push([name,key,'source','pass'].join(','));continue
   }
   let expected=v,actual=seen;
   if(type==='color'){
    const {red,green,blue,alpha}=seen.color;
    actual=[red,green,blue,alpha];
    if(v==='transparent')expected=[0,0,0,0];
    else if(v.startsWith('#'))expected=[...(v.length===7?v+'ff':v).slice(1).match(/../g).map(c=>parseInt(c,16))];
    else {const [r,g,b,a]=v.slice(5,-1).split(',').map(Number);expected=[r,g,b,Math.round(a*255)]}
   }
   if(type==='duration'||type==='length')expected=Number.parseFloat(v);
   assert.deepEqual(actual,expected,name+'.'+key);
   direct++;results.push([name,key,'native','pass'].join(','));
  }
 }
 console.log(direct,'native properties,',curve,'easing declarations passed');
 if(scoped){
  f.scheme=1;f.overrides=new slint.ArrayModel(['#123456']);
  const first=slug(Object.keys(themes.webLightTheme).find(k=>kind(k)==='color')).replaceAll('-','_');
  for(const index of [-1,Object.keys(themes).length]){
   ui.local_index=index;
   assert.deepEqual(Object.values(ui[first].color).slice(0,3),[18,52,86]);
  }
 }
 return results;
}
const {themes}=vmUtf8.json(require('node:path').resolve(__dirname,'../catalog/themes.json'));
fs.writeFileSync(path.join(out,'theme-audit.csv'),verify(themes,path.join(root,'tokens/fluent.slint')).join('\n'));
if(process.argv.includes('--custom')){
 const {light,dark}=JSON.parse(vmUtf8.read(path.join(out,'rufluent.json')));
 verify({...themes,customLight:light,customDark:dark},path.join(out,'fluent.slint'));
}


fs.writeFileSync(path.join(out,'scoped-audit.csv'),verify(require('./variants.cjs').resolve(themes,vmUtf8.json(require('node:path').resolve(__dirname,'../tokens/variants.json'))),path.join(root,'tokens/fluent.slint'),true).join('\n'));
