const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const dir=path.resolve(__dirname,'../.local/persona-themes');
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'persona.jsx')],loader:{'.svg':'dataurl'},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const {Probe}=slint.loadSource(`
export component Probe inherits Window {
    in property <string> sample;
    in property <string> family;
    in property <int> sizepx;
    in property <int> weight;
    measure := Text {
        visible: false; text: root.sample;
        font-family: root.family; font-size: root.sizepx*1px; font-weight: root.weight;
    }
    out property <float> advance: measure.preferred-width/1px;
}`,path.join(__dirname,'persona-advances.slint'),{style:'fluent',quiet:true});
async function run(){
 const browser=await chromium.launch({channel:'chrome'});
 const rows=new Map();
 try{
  const page=await browser.newPage({locale:'en-US',viewport:{width:1248,height:960}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  const cases=vmUtf8.json(path.join(dir,'tests.json')).filter(c=>c.lines===4&&!c.rtl&&!c.compact);
  assert.deepEqual(cases.map(c=>c.scheme),Array.from({length:9},(_,i)=>i));
  for(const c of cases){
   await page.evaluate(c=>window.show(c),c);
   await page.locator(`[data-id="${c.id}"]`).waitFor();
   const samples=await page.locator('.fui-Persona').evaluateAll(nodes=>nodes.flatMap(el=>
    ['primaryText','secondaryText','tertiaryText','quaternaryText'].map(key=>{
     const slot=el.querySelector('.fui-Persona__'+key),css=getComputedStyle(slot);
     const text=slot.textContent,range=document.createRange();
     range.setStart(slot.firstChild,0);
     const widths=Array.from(text,(_,i)=>{
      range.setEnd(slot.firstChild,i+1);
      return range.getBoundingClientRect().width;
     });
     return {text,widths,family:css.fontFamily.split(',')[0].replaceAll('"',''),sizepx:parseFloat(css.fontSize),weight:+css.fontWeight,spacing:css.letterSpacing};
    })));
   assert.equal(samples.length,144);
   for(const sample of samples){
    if(sample.family==='-apple-system')sample.family='Segoe UI';
    rows.set(JSON.stringify(sample),sample);
   }
  }
 }finally{await browser.close()}
 const ui=new Probe();
 for(const row of rows.values()){
  const {family,sizepx,weight,text,widths}=row;
  Object.assign(ui,{family,sizepx,weight});
  // Keep the actual font size. Subtract the separator run to cancel whole-pixel rounding.
  const measure=s=>{ui.sample=s.repeat(64)+'|';return ui.advance};
  const empty=measure('|');
  const width=s=>(measure(s+'|')-empty)/64;
  // Range ends inside a shaped run. Retain the kerning of the following pair.
  row.actual=widths.map((_,i)=>width(text.slice(0,i+2))-width(text.slice(i+1,i+2)));
  row.delta=row.actual.map((w,i)=>w-widths[i]);
  row.max=Math.max(...row.delta.map(Math.abs));
 }
 const report=[...rows.values()].sort((a,b)=>b.max-a.max);
 fs.writeFileSync(path.join(dir,'advances.json'),JSON.stringify(report,null,2));
 const positions=report.reduce((n,r)=>n+r.widths.length,0);
 console.log('Persona advances',report.length,positions,'max',report[0]?.max);
 assert.equal(report.length,16);
 assert.equal(positions,140);
 assert.ok(report.every(r=>r.spacing==='normal'||r.spacing==='0px'));
 assert.ok(report.every(r=>r.max<0.1));
}
run().catch(e=>{console.error(e);process.exitCode=1});
