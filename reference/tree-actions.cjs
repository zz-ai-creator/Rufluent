const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const slint=require('slint-ui'),{read}=require('../tools/utf8.cjs');
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree-actions.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const file=path.resolve(__dirname,'../gallery/only-tree-actions.slint');
const keys={Tab:'Tab',Enter:'Return',Space:'Space',ArrowDown:'DownArrow',ArrowLeft:'LeftArrow',ArrowRight:'RightArrow'};
const source=read(file).replace('inherits Window {','inherits Window { out property<string> log;'+
 Object.entries(keys).map(([n,k])=>'out property<string> k'+n+':Key.'+k+';').join(' '))
 .replaceAll('root.last =','root.log +=');
const dynamic=source.replace('private property <[TreeAction]> tools:', 'in property <[TreeAction]> tools:')
 .replace('    Text { x:20px;', '    FocusScope { x:0px; width:1px; height:1px; } Text { x:20px;');
const Dynamic=slint.loadSource(dynamic,file,{style:'fluent',quiet:true}).TreeActionsDemo;
const {TreeActionsDemo}=slint.loadSource(source,file,{style:'fluent',quiet:true});
async function run(browser,treegrid,rtl,small){
 const p=await browser.newPage({viewport:{width:380,height:180}});
 await p.setContent('<div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),{rtl,small,mode:treegrid?'treegrid':'tree'});
 await p.waitForSelector('[data-row]');
 const ui=new TreeActionsDemo({treegrid,rtl,small});
 const send=e=>ui.window.dispatchEvent(e);
 send({type:'window-active-changed',active:true});
 const forward=rtl?'ArrowLeft':'ArrowRight';
 const steps=['Tab',treegrid?'ArrowRight':'Tab',forward,'Enter','Space',forward,'ArrowDown','Tab','Enter','edit','delete','Enter','Space'];
 for(const step of steps){
  if(keys[step]){
   await p.keyboard.press(step);
   for(const type of ['key-pressed','key-released'])send({type,text:ui['k'+step]});
  } else {
   const row=p.locator('[data-row="0"]');
   const y=small?32:36;
   await p.mouse.move(160,y);
   send({type:'pointer-moved',position:{x:160,y}});
   const box=await row.locator('button').nth(step==='edit'?0:1).boundingBox({timeout:1500});
   assert.equal(box.width,24);assert.equal(box.height,24);
   const position={x:box.x+12,y:box.y+12};
   await p.mouse.click(position.x,position.y);
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position,button:'left'});
  }
  const expected=await p.evaluate(()=>{
   const el=document.activeElement;
   return [Number(el.closest('[data-row]')?.dataset.row??-1),['Edit','Delete'].indexOf(el.getAttribute('aria-label')),events.join('')];
  });
  assert.deepEqual([ui.activeRow,ui.action,ui.log],expected,JSON.stringify({treegrid,rtl,small,step}));
 }
 await p.close();
 console.log({treegrid,rtl,small},steps.length,'steps matched');
}
async function disabled(browser,treegrid,rtl,mask){
 const actions=[...mask].map((v,i)=>({label:'A'+i,disabled:v!=='0',focusable:v==='f'}));
 const p=await browser.newPage({viewport:{width:380,height:180}});
 await p.setContent('<div id="root"></div><button id="end">End</button>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),{treegrid,rtl,actions,mode:treegrid?'treegrid':'tree'});
 await p.waitForSelector('[data-row]');
 const ui=new Dynamic({treegrid,rtl});
 ui.tools=new slint.ArrayModel(actions.map(a=>({label:a.label,value:a.label,disabled:a.disabled,disabled_focusable:a.focusable})));
 ui.window.dispatchEvent({type:'window-active-changed',active:true});
 const readFocus=()=>p.evaluate(()=>{
   const el=document.activeElement;
   return [Number(el.closest('[data-row]')?.dataset.row??-1),el.tagName==='BUTTON'&&el.id!=='end'?Number(el.ariaLabel.slice(1)):-1,events.join('')];
  });
 const steps=['Tab',treegrid?'ArrowRight':'Tab'];
 if(mask!=='11111')steps.push('Enter','Space','ArrowRight','Shift+Tab','Tab','ArrowRight','Enter','ArrowLeft','ArrowLeft','Space');
 if(treegrid || mask!=='11111')steps.push('Tab');
 for(const step of steps){
  await p.keyboard.press(step);
  const shift=step==='Shift+Tab';
  if(shift)ui.window.dispatchEvent({type:'key-pressed',text:'\u0010'});
  for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:shift?ui.kTab:ui['k'+step]});
  if(shift)ui.window.dispatchEvent({type:'key-released',text:'\u0010'});
  const expected=await readFocus();
  assert.deepEqual([ui.activeRow,ui.action,ui.log],expected,JSON.stringify({treegrid,rtl,mask,step}));
 }
 let clicks=0;
 for(const i of [0,1,2,3,4]){
  const row=p.locator('[data-row="0"]');
  await p.mouse.move(160,36);
  ui.window.dispatchEvent({type:'pointer-moved',position:{x:160,y:36}});
  const box=await row.locator('button').nth(i).boundingBox({timeout:1500});
  const position={x:box.x+box.width/2,y:box.y+box.height/2};
  assert.equal(position.y,36,'reference row must stay in the viewport');
  await p.mouse.click(position.x,position.y);
  for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
   ui.window.dispatchEvent({type,position,button:'left'});
  }
  const expected=await readFocus();
  assert.deepEqual([ui.activeRow,ui.action,ui.log],expected,JSON.stringify({treegrid,rtl,mask,i}));
  clicks++;
 }
 await p.close();
 return steps.length+clicks;
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{for(const grid of [true,false])for(const rtl of [false,true])for(const small of [false,true])await run(browser,grid,rtl,small);
 let checks=0;
 for(const grid of [true,false])for(const rtl of [false,true])for(const mask of ['10101','11011','11111','f1101']){
  checks+=await disabled(browser,grid,rtl,mask);
 }
 console.log(checks,'disabled action steps matched');
 }
 finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
