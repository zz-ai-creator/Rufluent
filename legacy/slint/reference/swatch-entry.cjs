const {chromium}=require('playwright-core');
const path=require('node:path'),fs=require('node:fs');
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'swatch-entry.jsx')],
  write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const tests=[];
  for(const mask of [1,9,15,0])for(const tab of [false,true])for(const rtl of [false,true])for(const reverse of [false,true]){
   const c={mask,reverse,rtl,tab,steps:[]};
   const p=await browser.newPage();
   await p.setContent('<div id="root"></div>');
   await p.addScriptTag({content:code});
   await p.evaluate(o=>mount(o),c);
   await p.waitForTimeout(120);
   const enter=reverse?'Shift+Tab':'Tab',exit=reverse?'Tab':'Shift+Tab';
   const keys=mask===15?[enter,exit]:[enter,'Space',exit,enter,'ArrowRight','Enter','ArrowLeft','Home','End','Space'];
   if(!tab&&mask!==15)keys.push(enter,exit);
   if(mask!==15)keys.push(
    'down:Space','down:Space','up:Space',
    'down:Enter','down:Enter','up:Enter',
    'down:Space','ArrowRight','ArrowLeft','up:Space',
    'down:Space',exit,'up:Space',enter,
    'down:Space','Escape','up:Space',
    'down:Space','ArrowRight','down:Space','up:Space',
    'down:Space','Enter','up:Space');
   for(const key of keys){
    const [kind,name]=key.split(':');
    if(name)await p.keyboard[kind](name);
    else await p.keyboard.press(key);
    await p.waitForTimeout(25);
    const state=await p.evaluate(()=>[document.activeElement.ariaLabel||document.activeElement.id,
      document.querySelector('[aria-checked=true]')?.ariaLabel||'-',historyLog.join('')].join('/'));
    c.steps.push({key,state});
   }
   if(!rtl&&mask===1&&!reverse)console.log(tab,c.steps.slice(-17).map(s=>s.state).join(' '));
   tests.push(c);
   await p.close();
  }
  fs.writeFileSync(path.resolve(__dirname,'../.local/swatch-entry.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
