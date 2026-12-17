const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {resolve}=require('./variants.cjs'),{themes}=vmUtf8.json(require('node:path').resolve(__dirname,'../catalog/themes.json'));
const variants=vmUtf8.json(require('node:path').resolve(__dirname,'../tokens/variants.json'));
const resolved=resolve(themes,variants);
for(const [name,{extends:parent,tokens}] of Object.entries(variants)){
 assert.deepEqual(resolved[name],{...resolved[parent],...tokens});
}
assert.throws(()=>resolve(themes,{a:{extends:'b',tokens:{}},b:{extends:'a',tokens:{}}}),/cycle/);
for(const tokens of [{oops:1},{fontSizeBase300:'15'},{colorBrandBackground:'rgba(300,0,0,0.1)'},{curveEasyEase:'cubic-bezier(2,0,0,1)'}]){
 assert.throws(()=>resolve(themes,{bad:{extends:'webLightTheme',tokens}}));
}
const slint=require('slint-ui');
const demo=slint.loadFile(path.resolve(__dirname,'../gallery/only-variants.slint'),{style:'fluent',quiet:true});
const w=new demo.Variants();
for(const index of [8,7,0,1,2,3,4,5,6,7,8]){
 w.child=index;
 const theme=Object.values(resolved)[index];
 assert.equal(w.face,index>=7?'Arial':'Segoe UI');
 assert.equal(w.size,parseFloat(theme.fontSizeBase300));
 const {red,green,blue}=w.ink.color;
 assert.deepEqual([red,green,blue],theme.colorBrandBackground.slice(1).match(/../g).map(x=>parseInt(x,16)));
}
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'variants.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:864,height:164}});
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.waitForSelector('button',{timeout:2500});
  const boxes=await p.evaluate(()=>[...document.querySelectorAll('.fui-Body1,button')].map(el=>{
   const {x,y,width,height}=el.getBoundingClientRect();
   return [el.innerText,x,y,width,height];
  }));
  assert.equal(boxes.length,9);
  fs.writeFileSync('.local/variants-boxes.json',JSON.stringify(boxes));
  await p.screenshot({path:'.local/variants-react.png'});
 }finally{await browser.close()}
})();
