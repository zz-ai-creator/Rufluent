const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/grid-provider');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'grid.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[],p=await browser.newPage({viewport:{width:624,height:222}});
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(let id=0;id<18;id++){
  const cfg={id,scheme:id>>1,rtl:Boolean(id%2),appearance:'brand',mode:'cell',swap:false,removed:false};
  const steps=[];
  for(const cmd of (id<4?['base','select','sort','swap','reverse','remove','restore','all']:['base'])){
   if(cmd==='swap')cfg.swap=true;
   if(cmd==='remove'||cmd==='restore')cfg.removed=cmd==='remove';
   let pointer=null;
   if(['select','sort','reverse','all'].includes(cmd)){
    const idx={select:8,sort:1,reverse:2,all:0}[cmd];
    const b=await p.locator('[role=gridcell],[role=columnheader]').nth(idx).boundingBox();
    pointer=[b.x+b.width/2,b.y+b.height/2];await p.mouse.click(...pointer);await p.mouse.move(1,1);
   }else await p.evaluate(o=>{document.documentElement.dir=o.rtl?'rtl':'ltr';show(o)},cfg);
   await p.waitForTimeout(180);
   const data=await p.evaluate(swap=>{
    const rows=[...document.querySelectorAll('[role=row]')];
    const cells=r=>[...r.querySelectorAll('[role=gridcell],[role=columnheader]')];
    const label=r=>cells(r)[swap?2:1].innerText;
    const selected=rows.slice(1).filter(r=>r.getAttribute('aria-selected')==='true').map(label);
    const headers=cells(rows[0]).slice(1);
    const idx=headers.findIndex(h=>['ascending','descending'].includes(h.getAttribute('aria-sort')));
    const order=idx<0?'none':headers[idx].getAttribute('aria-sort');
    const state=[label(rows[1]),['Design','Assets','Export'].filter(n=>selected.includes(n)).map(n=>n[0]).join(''),idx,order].join('/');
    const boxes=rows.flatMap(r=>cells(r).map(c=>c.getBoundingClientRect().toJSON()));
    return {state,boxes};
   },cfg.swap);
   await p.screenshot({path:path.join(dir,id+'-'+steps.length+'.png')});
   steps.push({...data,cmd,pointer,swap:cfg.swap,removed:cfg.removed});
  }
  tests.push({id,scheme:cfg.scheme,rtl:cfg.rtl,steps});
 }
 console.log(tests[0].steps.map(s=>s.state));
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
