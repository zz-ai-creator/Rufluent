const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const scoped=process.argv.includes('--themes');
const grayscale=process.argv.includes('--grayscale');
const dir=path.resolve(__dirname,scoped?'../.local/tag-picker-themes':'../.local/tag-picker-wrap',grayscale?'grayscale':'.');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tag-picker.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:grayscale?['--disable-lcd-text']:[]});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width:416,height:340}});
 p.on('pageerror',err=>console.error(err.message));
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(let scheme=scoped?0:-1;scheme<(scoped?9:0);scheme++)for(const size of ['medium','large','extra-large'])for(const rtl of [false,true])for(const width of [250,300,344]){
 const id=tests.length;
 const cfg={id,scheme,size,rtl,width,dark:scoped?false:rtl,initial:['Design','Motion','Archive','Review','Work','Team']};
 await p.evaluate(o=>show(o),cfg);
 await p.waitForSelector('[role=combobox]',{timeout:2500});
 await p.waitForFunction(id=>document.querySelector("[data-test-case]")?.dataset.testCase===String(id),id,{timeout:2500});
 await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
 const boxes=await p.evaluate(()=>[...document.querySelectorAll('[class*="fui-Tag"]')].filter(e=>e.getBoundingClientRect().height).map(e=>{
 const {x,y,width,height}=e.getBoundingClientRect();
 return [e.classList[0],x,y,width,height];
 }));
 cfg.labels=await p.evaluate(()=>Array.from(document.querySelectorAll('.fui-Tag__primaryText'),el=>{
  const style=getComputedStyle(el),r=el.getBoundingClientRect();
  const left=parseFloat(style.paddingLeft),right=parseFloat(style.paddingRight);
  return [el.textContent,r.left+left,r.width-left-right];
 }));
 await p.screenshot({path:path.join(dir,id+'.png')});
 tests.push({...cfg,boxes});
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
