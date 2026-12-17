const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const provider=process.argv.includes('--provider');
const dir=path.resolve(__dirname,provider?'../.local/message-provider':'../.local/message-bar');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'message-bar.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let scheme=0;scheme<(provider?9:2);scheme++)for(const rtl of [false,true]){
 const p=await browser.newPage({viewport:{width:560,height:544}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
   const c={id:tests.length,scheme,dark:scheme===1,rtl,steps:[]};
   await p.mouse.move(0,0);
   c.boxes=await p.evaluate(o=>{document.activeElement.blur();events.length=0;return show(o)},c);
   const save=async name=>{await p.waitForTimeout(150);await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')})};
   await save('base');
   c.replay=[{key:'base',events:'',frame:'base'}];
   const record=async (key,extra={})=>c.replay.push({key,events:await p.evaluate(()=>events.join('')),...extra});
   for(let j=0;j<10;j++){
     await p.keyboard.press('Tab');
     if(j===0)await save('focus');
     await record('Tab',j===0?{frame:'focus'}:{});
     const key=j%2?'Space':'Enter';
     await p.keyboard.press(key);
     await record(key);
     c.steps.push(await p.evaluate(()=>events.join('')));
   }
   await p.mouse.click(16+12+12,16+18);
   await record('click',{target:[40,34]});
   const close=await p.getByRole('button',{name:'Close'}).first().boundingBox();
   const target=[Math.round(close.x+close.width/2),Math.round(close.y+close.height/2)];
   await p.mouse.click(...target);
   await record('click',{target});
   c.last=await p.evaluate(()=>events.join(''));
   tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
