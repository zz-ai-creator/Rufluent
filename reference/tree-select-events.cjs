const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const {read}=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const steps=['Tab','ArrowRight','ArrowDown','ArrowRight','ArrowDown','Space','Space','Space',
 'Home','Space','ArrowLeft','Space','ArrowRight','ArrowDown','ArrowRight','End','Space',
 1,1,0,'Space','ArrowDown','Space','Home',2,'ArrowLeft','Space','End',0,'ArrowLeft','ArrowRight','Enter','ArrowUp','ArrowDown','ArrowUp','ArrowRight',
 'row','ArrowDown',0,'ArrowUp','ArrowDown','Space','Home','ArrowRight'].flatMap(
 step=>step==='Space'?['SpaceDown','SpaceUp']:[step]);
const file=path.resolve(__dirname,'../gallery/only-tree-select.slint');
const keys=Object.entries({Tab:'Tab',Enter:'Return',ArrowUp:'UpArrow',Space:'Space',ArrowRight:'RightArrow',ArrowLeft:'LeftArrow',ArrowDown:'DownArrow',Home:'Home',End:'End'})
 .map(([key,name])=>'out property <string> k'+key+':Key.'+name+';').join(' ');
const source=read(file).replace('inherits Window {','inherits Window { out property<string> trace:root.title; out property<int> selector:tree.focused-selector; out property<string> changes;'+keys)
 .replace('check-change(v,b) => {','check-change(v,b) => { root.changes += v + (b ? "+" : "-");');
const {TreeSelectDemo}=slint.loadSource(source,file,{style:'fluent',quiet:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree-select.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function run(browser,cfg){
 const page=await browser.newPage({viewport:{width:380,height:300}});
 await page.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await page.addScriptTag({content:code});
 await page.evaluate(o=>show({...o,trace:true}),cfg);
 const rows=page.locator('[role=treeitem]');
 await rows.first().waitFor();
 const ui=new TreeSelectDemo(cfg);
 const send=e=>ui.window.dispatchEvent(e);
 send({type:'window-active-changed',active:true});
 for(const [index,step] of steps.entries()){
  if(step==='SpaceDown'||step==='SpaceUp'){
   const down=step==='SpaceDown';
   if(down)await page.keyboard.down('Space');else await page.keyboard.up('Space');
   send({type:down?'key-pressed':'key-released',text:ui.kSpace});
  }else if(typeof step==='number'||step==='row'){
   const box=await (step==='row'?rows.first():rows.nth(step).locator('input')).boundingBox();
   const position={x:Math.round(box.x+box.width/2),y:Math.round(box.y+box.height/2)};
   await page.mouse.click(position.x,position.y);
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position,button:'left'});
  }else{
   await page.keyboard.press(step);
   for(const type of ['key-pressed','key-released'])send({type,text:ui['k'+step]});
  }
  const expected=await rows.evaluateAll(rs=>{
   const marks=rs.map(r=>({true:'1',false:'0',mixed:'m'})[r.ariaChecked??r.ariaSelected]).join('');
   const open=rs.filter(r=>r.ariaExpanded==='true').map(r=>r.dataset.name).join('-');
   return ['Check/'+rs.indexOf(document.activeElement)+'/'+open+'/'+marks,window.changes.join(''),rs.findIndex(r=>r.querySelector('input')===document.activeElement)];
  });
  assert.deepEqual([ui.trace,ui.changes,ui.selector],expected,JSON.stringify({cfg,index,step}));
 }
 await page.close();
 console.log(JSON.stringify(cfg),steps.length,'focus, selection and event comparisons');
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{for(const single of [false,true])for(const rtl of [false,true])await run(browser,{single,rtl})}
 finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
