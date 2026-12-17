const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const out=path.resolve(__dirname,'../.local/badge-slots');
fs.mkdirSync(out,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'badge-slots.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const items=[];
for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true])
 for(const size of ['tiny','extra-small','small','medium','large','extra-large'])
 for(let mode=0;mode<4;mode++)for(const width of [0,3,28])
 for(const position of [0,1,2])items.push({scheme,rtl,size,mode,width,icon:position!==0,after:position===2});
function probe(counter){
 const component=counter?'RCounterBadge':'RBadge';
 const src=`import { RBadge, RCounterBadge, BadgeSize } from "badge.slint";
 export component Probe inherits Window {
    in property <int> scheme;
    in property <bool> rtl;
    in property <bool> after;
    in property <bool> with-icon;
    in property <int> mode;
    in property <BadgeSize> size;
    in property <float> extent;
    badge := ${component} {
        theme-index: root.scheme; size: root.size; rtl: root.rtl; icon-after: root.after;
        icon: root.with-icon ? @image-url("../icons/fluent/Checkmark20Regular.svg") : @image-url("");
        content-width: root.extent*1px;
        ${counter?'count: root.mode == 2 ? 215 : 0; dot: root.mode == 3;':''}
        Rectangle { width: badge.content-width; height: 4px; background: badge.foreground; }
    }
    out property <string> family: badge.content-family;
    out property <float> weight: badge.content-weight;
    out property <float> fontsize: badge.content-size/1px;
    out property <color> ink: badge.foreground;
    out property <string> generated: badge.text;
    out property <bool> shown: badge.visible;
    out property <[float]> geometry: [badge.width/1px,badge.height/1px,badge.content-left/1px,badge.icon-left/1px];
 }`;
 return new (slint.loadSource(src,path.resolve(__dirname,'../base/badge-slot-test.slint'),{style:'fluent',quiet:true}).Probe)();
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 let boxes=[];
 try{
  const page=await browser.newPage();
  await page.setContent('<body><div id="root"></div>');
  await page.addScriptTag({content:code});
  for(let i=0;i<items.length;i+=432){
   const batch=items.slice(i,i+432);
   await page.evaluate(data=>window.show(data),batch);
   await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
   const result=await page.locator('[data-test]').evaluateAll(nodes=>nodes.map(el=>{
    const rect=el.getBoundingClientRect();
    const child=el.querySelector('[data-child]').getBoundingClientRect();
    const icon=el.querySelector('svg');
    const css=getComputedStyle(el);
    const first=css.fontFamily.split(',')[0].replaceAll('"','').trim();
    const family=first==='-apple-system'?'Segoe UI':first;
    const style=[family,parseFloat(css.fontSize),Number(css.fontWeight),css.color];
    const geometry=[rect.width,rect.height,child.left-rect.left,...(icon?[icon.getBoundingClientRect().left-rect.left]:[])];
    return {geometry,style};
   }));
   assert.equal(result.length,batch.length);
   boxes.push(...result);
  }
 }finally{await browser.close()}
 const normal=probe(false),counter=probe(true);
 const rows=items.map((item,i)=>{
   const {width,icon,...props}=item,ui=item.mode?counter:normal;
   Object.assign(ui,props,{extent:width,with_icon:icon});
   assert.equal(ui.generated,'');
   assert.equal(ui.shown,true);
   const {red,green,blue}=ui.ink.color;
   const typography=[ui.family,ui.fontsize,ui.weight,'rgb('+[red,green,blue].join(', ')+')'];
   assert.deepEqual(typography,boxes[i].style,JSON.stringify(item));
   const expected=boxes[i].geometry,actual=Array.from(ui.geometry).slice(0,expected.length);
   assert.equal(expected.length,item.icon?4:3);
   return {item,typography,expected,actual,pass:expected.every((v,k)=>Math.abs(v-actual[k])<0.01)};
 });
 fs.writeFileSync(path.join(out,'geometry.json'),JSON.stringify(rows));
 const failures=rows.filter(row=>!row.pass);
 console.log(rows.length,'badge slot layouts, mismatches',failures.length);
 if(failures.length)console.log(failures.slice(0,2));
 assert.equal(failures.length,0);
})().catch(e=>{console.error(e);process.exitCode=1});
