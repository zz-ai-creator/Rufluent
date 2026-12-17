const assert=require('node:assert/strict'),path=require('node:path');
const {chromium}=require('playwright-core');
const slint=require('slint-ui'),{read}=require('../tools/utf8.cjs');
const file=path.resolve(__dirname,'../gallery/only-tree-actions.slint');
const keys={Tab:'Tab',ArrowRight:'RightArrow',ArrowDown:'DownArrow',Enter:'Return',Space:'Space'};
const source=read(file).replace('inherits Window {','inherits Window { out property<string> log;'+
 Object.entries(keys).map(([n,k])=>'out property<string> k'+n+':Key.'+k+';').join(' '))
 .replaceAll('root.last =','root.log +=')
 .replace('    Text { x:20px;', '    FocusScope { x:0px; width:1px; height:1px; } Text { x:20px;');
const {TreeActionsDemo}=slint.loadSource(source,file,{style:'fluent',quiet:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree-actions.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(browser,rtl,shown,mouse){
 const page=await browser.newPage({viewport:{width:380,height:180}});
 await page.setContent('<div id="root"></div><button id="end">End</button>');
 await page.addScriptTag({content:code});
 const render=visible=>page.evaluate(o=>show(o),{rtl,mode:'treegrid',visibility:[visible,!visible]});
 await render(shown);
 await page.waitForSelector('[data-row]');
 const ui=new TreeActionsDemo({rtl,alpha_visibility:shown?'shown':'hidden',beta_visibility:shown?'hidden':'shown'});
 const send=e=>ui.window.dispatchEvent(e);
 const requests=[];
 ui.visibility_request=(name,visible)=>requests.push([name,visible]);
 send({type:'window-active-changed',active:true});
 const steps=mouse==='remove'?['Tab','ArrowRight','SpaceDown','hide','SpaceUp','Enter']:mouse?['over','away','alpha','beta']:['Tab','ArrowRight','Enter','ArrowDown','ArrowRight','Enter','Tab'];
 for(const step of steps){
  if(step==='hide'){
   shown=false;
   await render(false);
   ui.alpha_visibility='hidden';ui.beta_visibility='shown';
  }else if(step==='SpaceDown'||step==='SpaceUp'){
   const down=step==='SpaceDown';
   if(down)await page.keyboard.down('Space');else await page.keyboard.up('Space');
   send({type:down?'key-pressed':'key-released',text:ui.kSpace});
  }else if(keys[step]){
   await page.keyboard.press(step);
   for(const type of ['key-pressed','key-released'])send({type,text:ui['k'+step]});
  }else{
   const click=step==='alpha'||step==='beta';
   const position={x:click?(rtl?64:316):160,y:step==='away'?128:step==='beta'?70:36};
   await page.mouse.move(position.x,position.y);
   send({type:'pointer-moved',position});
   if(click){
    await page.mouse.click(position.x,position.y);
    for(const type of ['pointer-pressed','pointer-released'])send({type,position,button:'left'});
   }
  }
  await wait(40);
  const result=await page.evaluate(()=>{
   const active=document.activeElement;
   return {focus:[Number(active.closest('[data-row]')?.dataset.row??-1),['Edit','Delete'].indexOf(active.ariaLabel),events.join('')],
    rows:[...document.querySelectorAll('[data-row]')].map(r=>[r.querySelectorAll('button').length,r.querySelector('.fui-TreeItemLayout__aside')?.textContent??'']),
    requests:window.visibility};
  });
  assert.deepEqual(result.rows,[shown,!shown].map(v=>v?[2,'']:[0,'v2']));
  assert.deepEqual([ui.activeRow,ui.action,ui.log],result.focus,JSON.stringify({rtl,shown,step}));
  if(step==='over'||step==='away'||step==='Tab'&&result.focus[0]===0&&result.focus[1]===-1){
   assert.deepEqual(requests,result.requests);
  }
 }
 await page.close();
 return steps.length;
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  let count=0;
  for(const rtl of [false,true])for(const shown of [false,true])for(const mouse of [false,true])count+=await run(browser,rtl,shown,mouse);
  for(const rtl of [false,true])count+=await run(browser,rtl,true,'remove');
  console.log(count,'controlled visibility steps matched');
 }finally{slint.quitEventLoop();await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
