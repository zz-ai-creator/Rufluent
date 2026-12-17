const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/buttons');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'buttons.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:900,height:340}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.waitForSelector('button',{timeout:3000});
 const read=()=>p.locator('button').evaluateAll(nodes=>nodes.map(b=>{
 const s=getComputedStyle(b),r=b.getBoundingClientRect();
 return [r.x,r.y,r.width,r.height,s.fontSize,s.fontWeight,s.padding,s.borderRadius,s.backgroundColor,s.color,s.borderColor,...[...b.children].map(c=>[c.getBoundingClientRect().width,getComputedStyle(c).fontSize,getComputedStyle(c).color])];
 }));
 const buttons=p.locator('button');
 for(let i=0;i<18;i++)await buttons.nth(i).click();
 assert.deepEqual(await p.evaluate(()=>actions),Array(3).fill([0,1,2,3,'primary','menu']).flat());
 await buttons.nth(1).press('Space');
 assert.equal(await buttons.nth(1).getAttribute('aria-pressed'),'false');
 for(const i of [7,13])await buttons.nth(i).click();
 await p.mouse.move(1,1);
 await p.evaluate(()=>document.activeElement.blur());
 for(const dark of [false,true])for(const appearance of ['secondary','primary','outline','subtle','transparent'])for(const [disabled,shape,checked] of [[false,'rounded',false],[true,'rounded',false],[false,'circular',true],[false,'square',true]]){
 const name=[+dark,appearance,+disabled].join('-')+(checked?'-'+shape:'');
 await p.evaluate(async args=>{show(...args);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))},[dark,appearance,disabled,shape,checked]);
 await p.waitForTimeout(150);
 for(const i of [1,7,13])assert.equal(await buttons.nth(i).getAttribute('aria-pressed'),String(checked));
 fs.writeFileSync(path.join(dir,name+'.json'),JSON.stringify(await read()));
 await p.screenshot({path:path.join(dir,name+'.png')});
 }
 }finally{await browser.close()}
})();
