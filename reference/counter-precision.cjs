const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {execFileSync}=require('node:child_process');
const {chromium}=require('playwright-core');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const bin=path.resolve(__dirname,'../.local/counter-host.exe');
const dir=path.resolve(__dirname,'../.local/badges');
fs.mkdirSync(dir,{recursive:true});
const bits=new DataView(new ArrayBuffer(8));
function encode(v){bits.setFloat64(0,v);return bits.getBigUint64(0).toString(16)}
function decode(v){bits.setBigUint64(0,v);return bits.getFloat64(0)}
function predict(pairs){
 const input=pairs.map(([n,m])=>encode(n)+' '+encode(m)).join('\n')+'\n';
 const output=execFileSync(bin,{input,encoding:'utf8',maxBuffer:16*1024*1024}).trim().split(/\r?\n/);
 assert.equal(output.length,pairs.length);
 return output.map((row,i)=>{
  const [n,m]=pairs[i], [zero,display]=row.split(' ');
  assert.equal(zero,String(n===0));
  assert.equal(display,n>m?String(m)+'+':String(n),encode(n)+' / '+encode(m));
  return {zero:zero==='true',display};
 });
}
const fixed=[
 [0,99],[-0,-1],[0,-Infinity],[0.1+0.2,0.3],[0.1+0.2,99],
 [1.0000000000000002,1],[99,99],[99.00000000000001,99],
 [16777217,16777216],[16777217,16777217],[2**53-1,2**53],
 [1e-6,99],[1e-7,99],[Number.MIN_VALUE,99],[-Number.MIN_VALUE,0],
 [1e20,1e21],[1e21,1e21],[1e22,1e21],[1e23,Infinity],
 [Number.MAX_VALUE,Infinity],[-Number.MAX_VALUE,0],
 [Infinity,99],[Infinity,Infinity],[-Infinity,99],[NaN,99],[25,NaN],
 [100,99.12345678901234],[-3.125,-4.25],[-0,0],
];
const wide=[...fixed];
for(let exponent=0n;exponent<2047n;exponent++){
 for(const delta of [-2n,-1n,0n,1n,2n]){
  const x=decode((exponent<<52n)+delta);
  wide.push([x,Infinity],[-x,Infinity]);
 }
}
let seed=0x4d595df4d0f33173n;
function next(){
 seed=BigInt.asUintN(64,seed*6364136223846793005n+1442695040888963407n);
 return decode(seed);
}
for(let i=0;i<50000;i++){
 const n=next();
 wide.push([n,i%2?next():Infinity]);
}
const values=predict(wide);
console.log(values.length,'binary64 cases matched JavaScript');
const {PreciseCounters}=slint.loadFile(path.resolve(__dirname,'../gallery/only-counter-precision.slint'),{style:'fluent',quiet:true});
const gallery=new PreciseCounters();
const examples=predict([[-0,99],[16777217,16777217],[99.00000000000001,99],[0.1+0.2,99],[5e-324,99],[1e21,1e21]]);
assert.deepEqual(Array.from(gallery.numbers,({zero,display})=>({zero,display})),examples);
const source=`
 import { RCounterBadge, CounterValue } from "badge.slint";
 export component Probe inherits Window {
    in property <CounterValue> exact;
    in property <bool> dot;
    in property <bool> zero;
    in property <string> child;
    counter := RCounterBadge {
        precise-value: root.exact; count: 42; show-zero: root.zero;
        dot: root.dot; children: root.child;
    }
    out property <string> caption: counter.text;
    out property <bool> shown: counter.visible;
    out property <float> w: counter.width/1px;
    out property <float> h: counter.height/1px;
 }`;
const {Probe}=slint.loadSource(source,path.resolve(__dirname,'../base/counter-precision.slint'),{style:'fluent',quiet:true});
const cases=[];
fixed.forEach(([count,overflowCount],i)=>{
 for(const props of [{},{showZero:true},{dot:true},{children:0},{children:''},{children:'Open',dot:true}])
  cases.push({i,count,overflowCount,...props});
});
(async()=>{
 const bundle=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'badges.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage({viewport:{width:1280,height:800}});
  await page.setContent('<body><div id="root"></div>');
  await page.addScriptTag({content:bundle});
  await page.evaluate(data=>window.counters(data),cases.map(({i,...props})=>props));
  const nodes=page.locator('.fui-CounterBadge');
  await nodes.nth(cases.length-1).waitFor({state:'attached',timeout:5000});
  const expected=await nodes.evaluateAll(els=>els.map(el=>{
   const rect=el.getBoundingClientRect();
   return {caption:el.textContent,shown:getComputedStyle(el).display!=='none',h:rect.height,w:rect.width};
  }));
  assert.equal(expected.length,cases.length);
  const ui=new Probe();
  const report=cases.map((c,k)=>{
   Object.assign(ui,{exact:values[c.i],dot:!!c.dot,zero:!!c.showZero,child:String(c.children??'')});
   const {caption,shown,h,w}=ui,e=expected[k];
   return {count:encode(c.count),limit:encode(c.overflowCount),case:k,expected:e,actual:{caption,shown,h,w},
    pass:caption===e.caption&&shown===e.shown&&h===e.h&&Math.abs(w-e.w)<=1};
  });
  fs.writeFileSync(path.join(dir,'precision.json'),JSON.stringify(report,null,2));
  const failed=report.filter(x=>!x.pass);
  console.log(report.length,'React / Slint states, mismatches',failed.length);
  if(failed.length)console.log(failed.slice(0,2));
  assert.equal(failed.length,0);
  ui.exact={display:'',zero:false};ui.dot=false;ui.child='';
  assert.equal(ui.caption,'42');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
