const schemes=Array.from({length:9},(_,i)=>i);
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/switch');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'switch.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width:640,height:384}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const wide of [false,true])for(const scheme of schemes)for(const rtl of [false,true]){
   const c={id:tests.length,scheme,rtl,wide};
   await p.evaluate(o=>show(o),c);
   await p.waitForTimeout(250);
   assert.equal(await p.getByRole('switch',{name:'Preview'}).count(),24);
   c.boxes=await p.locator('.fui-Switch').evaluateAll(list=>list.map(item=>['indicator','label'].map(name=>{
    const {x,y,width,height}=item.querySelector('.fui-Switch__'+name).getBoundingClientRect();
    return [x,y,width,height].map(Math.round);
   })));
   await p.screenshot({path:path.join(dir,'react-'+c.id+'.png')});
   c.steps=[];
   const step=async action=>{
    if(typeof action==='string')await p.keyboard.press(action);
    else await p.mouse.click(...action);
    const state=await p.evaluate(()=>Array.from(document.querySelectorAll('.fui-Switch input'),el=>Number(el.checked)).join(''));
    c.steps.push({action,state});
   };
   for(const [n,boxes] of c.boxes.entries()){
    const [x,y,w,h]=boxes[0];
    await step([x+w/2,y+h/2]);
    if(n%4<2){
     await step('Enter');await step('Space');
     const [lx,ly,lw,lh]=boxes[1];
     await step([rtl?lx+lw-20:lx+20,ly+lh/2]);await step('Space');
    }
   }
   assert.equal(c.steps.at(-1).state,'01'.repeat(12));
   await p.mouse.move(1,1);
   await p.evaluate(()=>document.activeElement.blur());
   tests.push(c);
 }
 fs.writeFileSync(path.join(dir,"tests.json"),JSON.stringify(tests));
 }finally{await browser.close()}
})();
