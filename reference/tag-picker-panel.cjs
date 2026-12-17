const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const dir=path.resolve(__dirname,'../.local/tag-picker-panel');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tag-picker.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width:416,height:340}});
 p.on('pageerror',err=>console.error(err.message));
 await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true])for(const top of [4,290,148]){
 const id=tests.length,long=top===148;
 const cfg={id,scheme,rtl,top,long,preview:true,size:'medium'};
 await p.mouse.click(3,3);
 await p.evaluate(o=>show(o),cfg);
 await p.waitForFunction(id=>document.querySelector('[data-test-case]')?.dataset.testCase===String(id),id);
 await p.locator('.fui-Listbox[role=listbox]').waitFor({timeout:2500});
 await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
 const boxes=await p.evaluate(()=>[...document.querySelectorAll('[role=listbox],.fui-Option,.fui-OptionGroup__label,.fui-TagPickerOption__media,.fui-TagPickerOption__secondaryContent')].filter(el=>el.getBoundingClientRect().height).map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect(),s=getComputedStyle(el);
 return [el.classList[0],x,y,width,height,el.scrollHeight,s.color,s.backgroundColor,el.textContent.slice(0,12)];
 }));
 if(boxes.filter(b=>b[0]==='fui-Option').length!==(long?20:4))throw Error('Option count mismatch');
 tests.push({...cfg,boxes});
 await p.screenshot({path:path.join(dir,id+'.png')});
 await p.mouse.click(3,3);
 await p.keyboard.press('Tab');
 await p.evaluate(o=>show(o),{...cfg,id:'keyboard'+id});
 await p.waitForFunction(id=>document.querySelector('[data-test-case]')?.dataset.testCase==='keyboard'+id,id);
 await p.locator('.fui-Listbox[role=listbox]').waitFor({timeout:2500});
 await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
 await p.screenshot({path:path.join(dir,'keyboard-'+id+'.png')});
 if(long){
  const steps=tests.at(-1).steps=[];
  const cursor=()=>p.locator('[role=combobox]').evaluate(el=>[...document.querySelectorAll('.fui-Option')].findIndex(o=>o.id===el.getAttribute('aria-activedescendant')));
  tests.at(-1).beforeFocus=await cursor();
  await p.locator('[role=combobox]').focus();
  tests.at(-1).onFocus=await cursor();
  for(const key of ['ArrowDown','End','ArrowUp','PageUp','PageDown','Home','ArrowUp',...Array(9).fill('ArrowDown'),'End','Home']){
   await p.keyboard.press(key);
   await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
   const state=await p.locator('.fui-Listbox[role=listbox]').evaluate(list=>[
    [...list.querySelectorAll('.fui-Option')].findIndex(el=>el.hasAttribute('data-activedescendant-focusvisible')),list.scrollTop
   ]);
   steps.push({key,state});
  }
 }
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
