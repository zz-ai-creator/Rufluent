const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const provider=process.argv.includes('--provider');
const dir=path.resolve(__dirname,provider?'../.local/message-provider':'../.local/message-bar');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'message-bar.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function main(){
 const browser=await chromium.launch({channel:'chrome'});
 const trace=[];
 try{
  const p=await browser.newPage({viewport:{width:560,height:544}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const scheme of [0,7])for(const rtl of [false,true]){
   await p.evaluate(o=>show(o),{scheme,rtl});
   const row=p.locator('.fui-MessageBar').first();
   for(const width of [520,360,342,341,340,339,338,337,336,320,312,311,310,309,308,300,280,254,240,252,300,310,311,312,336,337,338,339,340,341,342,380,520]){
    const state=await row.evaluate(async(el,w)=>{
     el.style.width=w+'px';
     for(let n=0;n<3;n++)await new Promise(resolve=>requestAnimationFrame(resolve));
     const rect=el.getBoundingClientRect(),buttons=el.querySelectorAll('button');
     return {height:rect.height,multi:Math.abs(buttons[0].getBoundingClientRect().top-buttons[1].getBoundingClientRect().top)>1};
    },width);
    trace.push({scheme,rtl,width,...state});
   }
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'resize.json'),JSON.stringify(trace));
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const src=`
 import { RMessageBar } from "../base/message-bar.slint";
 export component Test inherits Window {
    width: 560px; height: 220px;
    in property <int> scheme;
    in property <bool> rtl;
    in property <length> span;
    out property <length> extent: bar.height;
    out property <bool> multi: bar.multiline;
    bar := RMessageBar {
        x: 16px; y: 16px; width: root.span; theme-index: root.scheme; rtl: root.rtl;
        heading: "Update"; message: "Project settings"; action: "Open"; dismissible: true;
    }
 }`;
 const ui=new (slint.loadSource(src,path.resolve(__dirname,'../gallery/message-reflow.slint'),{style:'fluent'}).Test)();
 const errors=[];
 for(const t of trace){
  ui.scheme=t.scheme;ui.rtl=t.rtl;ui.span=t.width;
  if(ui.multi!==t.multi||Math.abs(ui.extent-t.height)>0.5)errors.push([t.scheme,t.rtl,t.width,t.multi,t.height,ui.multi,ui.extent]);
 }
 console.log(trace.length,'reflows, mismatches',errors.length,JSON.stringify(errors.slice(0,26)));
 assert.equal(errors.length,0);
}
main().catch(e=>{console.error(e);process.exitCode=1});
