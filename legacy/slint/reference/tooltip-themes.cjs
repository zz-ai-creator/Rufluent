const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/tooltip-themes');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tooltip.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width:500,height:240}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true])for(const side of ['above','below-end','before','after'])for(const inverted of [false,true]){
  const id=tests.length,top=side==='above'&&inverted?8:104;
  const caption=side==='below-end'?'Preview the selected file before applying changes.':'Save changes';
  const cfg={scheme,rtl,side,inverted,arrow:side!=='before',top,caption,preview:true};
  await p.evaluate(o=>{document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},{...cfg,id});
  await p.locator('.fui-Tooltip__content[data-popper-placement]').waitFor({timeout:2500});
  await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
  const box=await p.locator('.fui-Tooltip__content').evaluate(el=>{
   const {x,y,width,height}=el.getBoundingClientRect();
   return [x,y,width,height,el.getAttribute('data-popper-placement')];
  });
  assert(box[2]>0 && box[3]>0);
  tests.push({id,cfg,box});
  await p.screenshot({path:path.join(dir,id+'.png')});
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
