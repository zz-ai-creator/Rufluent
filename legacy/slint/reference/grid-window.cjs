const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/grid-virtual');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'grid-virtual.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:624,height:440}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const details of [false,true])for(const scheme of [0,1,7])for(const rtl of [false,true])for(const size of ['medium','small','extra-small']){
  const id=tests.length;
  await p.evaluate(cfg=>{document.documentElement.dir=cfg.rtl?'rtl':'ltr';show(cfg)},{details,scheme,rtl,size,id});
  await p.waitForTimeout(140);
  const metrics=await p.evaluate(()=>{
   const rows=[...document.querySelectorAll('[role=row]')];
   const box=i=>rows[i].getBoundingClientRect();
   const h=box(1).height;
   const body=rows[1].parentElement;
   body.style.height=(420-box(1).y)+'px';
   body.style.overflow='hidden';
   return [h,box(1).y,rows.length,rows.slice(1).map((_,i)=>box(i+1).top-box(1).top)];
  });
  assert.equal(metrics[2],25);
  for(const start of [0,6,21]){
   const index=tests.length;
   const regions=await p.evaluate(([h,start])=>{
    const rows=[...document.querySelectorAll('[role=row]')];
    rows[1].parentElement.scrollTop=h[start];
    const top=rows[0].getBoundingClientRect().bottom;
    return rows.flatMap((r,i)=>[...r.querySelectorAll('[role=gridcell],[role=columnheader]')].map(cell=>{
     const b=cell.getBoundingClientRect();
     return [b.left,Math.max(i?top:20,b.top),b.right,Math.min(b.bottom,420)];
    })).filter(b=>b[3]-b[1]>=8);
   },[metrics[3],start]);
   await p.screenshot({path:path.join(dir,index+'.png')});
   fs.writeFileSync(path.join(dir,index+'.json'),JSON.stringify({details,scheme,rtl,size,'start-index':start}));
   tests.push({index,details,scheme,rtl,size,start,metrics,regions});
  }
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
