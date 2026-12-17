const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/info.slint');
const dir=path.resolve(__dirname,'../.local/info');
fs.mkdirSync(dir,{recursive:true});
const fields={family:'body.font-family',sizepx:'body.font-size/1px',leading:'(surface.height - 2*surface.inset)/1px',
 radius:'surface.corner/1px',bw:'root.width/1px',bh:'root.height/1px',br:'root.border-radius/1px'};
for(const [k,expr] of Object.entries({ink:'glyphimage.colorize',text:'body.color',paper:'surface.fill'}))
 for(const channel of ['red','green','blue'])fields[k+channel]=expr+'.'+channel;
const labels={labfamily:'caption.font-family',labsize:'caption.font-size/1px',labweight:'caption.font-weight',labheight:'root.preferred-height/1px',labred:'caption.color.red',labgreen:'caption.color.green',labblue:'caption.color.blue'};
const props=(prefix,fieldsToRead=fields)=>Object.entries(fieldsToRead).map(([k,v])=>'out property <'+(k.endsWith('family')?'string':'float')+'> '+k+': '+(prefix?prefix+'.'+k:v)+';').join('\n');
const label=vmUtf8.read(path.resolve(__dirname,'../base/field.slint')).split('export component RLabel')[1].split('export component')[0].replace('    caption :=',props('',labels)+'    caption :=');
const src=vmUtf8.read(file).replace('private property <color> fill','out property <color> fill')
 .replace('import { RLabel, FieldSize }','import { FieldSize }').replace('export { FieldSize }','import { Tokens as T } from "../tokens/theme.slint"; export component RLabel'+label)
 .replace('    Image {','    glyphimage := Image {').replace('    surface :=',props('')+'\n    surface :=')
 .replace('    button :=',props('button')+props('label',labels)+'\n    button :=')+`
 export component Probe inherits Window {
    width:560px;height:250px;
    in property <int> scheme; in property <int> idx;
    field := RInfoLabel { x:150px;y:138px;width:260px; text:"Name";info:"Profile";open:true;
      theme-index:root.scheme;size:[FieldSize.small,FieldSize.medium,FieldSize.large][root.idx]; }
    ${props('field')+props('field',labels)}
 }`;
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).Probe;
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'info.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const ui=new Probe(),p=await browser.newPage({viewport:{width:560,height:250}}),rows=[];
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(let scheme=0;scheme<9;scheme++)for(let idx=0;idx<3;idx++){
  Object.assign(ui,{scheme,idx});
  await p.evaluate(o=>show(o),{scheme,size:['small','medium','large'][idx],info:'Profile',top:138});
  await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
  await p.locator('.fui-InfoButton').press('Enter');
  const expected=await p.locator('.fui-PopoverSurface').evaluate(el=>{
   const s=getComputedStyle(el),b=getComputedStyle(document.querySelector('.fui-InfoButton'));
   const rgb=v=>v.match(/\d+/g).slice(0,3).map(Number);
   const l=getComputedStyle(document.querySelector('.fui-Label'));
   return [s.fontFamily.split(',')[0].replaceAll('"','').replace('-apple-system','Segoe UI'),...[s.fontSize,s.lineHeight,s.borderRadius,b.width,b.height,b.borderRadius].map(parseFloat),...rgb(b.color),...rgb(s.color),...rgb(s.backgroundColor),
    l.fontFamily.split(',')[0].replaceAll('"','').replace('-apple-system','Segoe UI'),...[l.fontSize,l.fontWeight,l.lineHeight].map(parseFloat),...rgb(l.color)];
  });
  await p.keyboard.press('Escape');
  await p.locator('.fui-PopoverSurface').waitFor({state:'detached'});
  Object.keys({...fields,...labels}).forEach((key,i)=>rows.push({scheme,idx,key,actual:ui[key],expected:expected[i]}));
 }
 fs.writeFileSync(path.join(dir,'styles.json'),JSON.stringify(rows,null,2));
 const errors=rows.filter(r=>r.actual!==r.expected);
 console.log(rows.length,'checks',errors.length,'errors',errors.slice(0,5));
 assert.equal(rows.length,621);assert.equal(errors.length,0);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
