const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const search=process.argv.includes('--search');
const dir=path.resolve(__dirname,search?'../.local/tree-search':'../.local/tree');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let id=0;id<4;id++){
  const cfg={search,id,dark:!!(id&1),small:id===1||id===2,rtl:id>=2,appearance:['subtle','subtle-alpha','transparent','subtle'][id]};
  const p=await browser.newPage({viewport:{width:380,height:300}});
  await p.setContent('<!doctype html><html dir="'+(cfg.rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('[role=treeitem]');
  const steps=[];
  async function step(key,target){
   if(key==='click')await p.mouse.click(...target);
   else if(target)await p.mouse.move(...target);
   else if(key!=='base')await p.keyboard.press(key);
   await p.waitForTimeout(260);
   const data=await p.evaluate(()=>{
    const rows=[...document.querySelectorAll('[role=treeitem]')];
    const box=e=>{const {x,y,width,height}=e.getBoundingClientRect();return [x,y,width,height]};
    const boxes=rows.flatMap(row=>[row,...row.querySelectorAll('[class*="Layout__"]')].map(el=>[el===row?'row':el.classList[0],...box(el)]));
    return {boxes,focus:rows.indexOf(document.activeElement),names:rows.map(r=>r.dataset.name).join('-'),open:rows.filter(r=>r.ariaExpanded==='true').map(r=>r.dataset.name).join('-')};
   });
   await p.screenshot({path:path.join(dir,id+'-'+steps.length+'.png')});
   steps.push({...data,key,target});
  }
  const forward='ArrowRight',back='ArrowLeft';
  for(const key of search?['base','Tab',forward,'s',forward,'s','S','s','k','1','m','c','_','z','s',back,'s','1','m','Home']:['base','Tab',forward,forward,forward,'ArrowDown',back,back,'End','Home','ArrowDown','Enter','End','ArrowUp','Home','Space'])await step(key);
  if(!search){await step('hover',[180,32]);await step('click',[180,32]);await step('away',[2,2]);}
  console.log(id,steps.map(s=>s.focus+':'+s.open).join(' '));
  tests.push({...cfg,steps});fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));await p.close();
 }
 }finally{await browser.close()}
})();
