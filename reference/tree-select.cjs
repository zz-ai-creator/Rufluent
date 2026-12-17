const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/tree-select');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree-select.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let id=0;id<4;id++){
  const cfg={id,dark:!!(id&1),small:id===1||id===2,rtl:!!(id&1),single:id>=2};
  const p=await browser.newPage({viewport:{width:380,height:300}});
  await p.setContent('<!doctype html><html dir="'+(cfg.rtl?'rtl':'ltr')+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector('[role=treeitem]');
  const steps=[];
  async function step(key,target){
   if(key==='click')await p.mouse.click(...target);
   else if(target)await p.mouse.move(...target);
   else if(key!=='base')await p.keyboard.press(key);
   await p.waitForTimeout(240);
   const data=await p.evaluate(()=>{
    const rows=[...document.querySelectorAll('[role=treeitem]')];
    const box=e=>{const {x,y,width,height}=e.getBoundingClientRect();return [x,y,width,height]};
    const boxes=rows.flatMap(row=>[row,...row.querySelectorAll('[class*="Layout__"]')].map(el=>[el===row?'row':el.classList[0],...box(el)]));
    const state=rows.map(r=>({true:'1',false:'0',mixed:'m'})[r.ariaChecked??r.ariaSelected]).join('');
    const controls=rows.map(r=>box(r.querySelector('input')));
    return {boxes,controls,state,focus:rows.indexOf(document.activeElement),names:rows.map(r=>r.dataset.name).join('-'),open:rows.filter(r=>r.ariaExpanded==='true').map(r=>r.dataset.name).join('-')};
   });
   await p.screenshot({path:path.join(dir,id+'-'+steps.length+'.png')});
   steps.push({...data,key,target});
  }
  for(const key of ['base','Tab','Space','ArrowRight','ArrowDown','ArrowRight','ArrowDown','Space','ArrowDown','Space','ArrowDown','Space','Space','Home','ArrowLeft','Space','ArrowRight'])await step(key);
  const click=async n=>{
   const [x,y,w,h]=steps.at(-1).controls[n];
   await step('click',[Math.round(x+w/2),Math.round(y+h/2)]);
   await step('away',[2,2]);
  };
  await click(1);await click(0);await click(4);
  await step('click',[195,32]);await step('away',[2,2]);
  console.log(id,steps.map(s=>s.focus+':'+s.state).join(' '));
  tests.push({...cfg,steps});fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));await p.close();
 }
 }finally{await browser.close()}
})();
