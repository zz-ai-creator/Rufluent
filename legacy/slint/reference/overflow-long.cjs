const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const themed=process.argv.includes('--themes');
const dir=path.resolve(__dirname,themed?'../.local/overflow-themes':'../.local/overflow-long');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'overflow-long.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(let scheme=0;scheme<(themed?9:2);scheme++){
 const c={id:tests.length,scheme,dark:scheme===1};
 const p=await browser.newPage({viewport:{width:560,height:340}});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(o=>show(o),scheme);
 const snap=async name=>{await p.waitForTimeout(250);await p.screenshot({path:path.join(dir,'react-'+c.id+'-'+name+'.png')})};
 const read=()=>p.evaluate(()=>[...document.querySelectorAll('#strip button')].filter(el=>el.offsetWidth).map(el=>[el.textContent||el.ariaLabel,el.offsetLeft,el.offsetWidth]));
 await snap('base');c.base=await read();
 await p.getByRole('button',{name:'More'}).click();
 await p.keyboard.press('End');await snap('end');
 c.rows=await p.getByRole('menuitem').allTextContents();
 c.menuBoxes=await p.getByRole('menuitem').evaluateAll(els=>els.map(el=>{
  const {x,y,width,height}=el.getBoundingClientRect();
  return [Math.round(x),Math.round(y),Math.round(width),Math.round(height)];
 }));
 c.focus=await p.evaluate(()=>document.activeElement.textContent);
 await p.keyboard.press('Enter');c.picked=await p.evaluate(()=>picked);
 await p.mouse.move(1,1);await snap("return");
 assert.equal(await p.evaluate(()=>document.activeElement.ariaLabel),"More");
 await p.mouse.click(12,278);await p.mouse.move(1,1);
 await p.evaluate(()=>document.querySelector('#strip').style.width='520px');
 await snap('wide');c.wide=await read();
 tests.push(c);await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }finally{await browser.close()}
})();
