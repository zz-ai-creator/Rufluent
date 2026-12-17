const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/rendering');
fs.mkdirSync(dir,{recursive:true});
function bundle(which,platform){
 const result=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'render-'+which+'.jsx')],bundle:true,write:false,minify:true,platform,packages:platform==='node'?'external':undefined,define:{'process.env.NODE_ENV':'"production"'}});
 return result.outputFiles[0].text;
}
process.env.NODE_ENV='production';
const server=bundle('server','node'),client=bundle('client','browser');
const holder={exports:{}};
new Function('module','exports','require',server)(holder,holder.exports,require);
const {renderReference}=holder.exports;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const report=[];
 const page=await browser.newPage({viewport:{width:500,height:340}});
 await page.setContent('<div id="root"></div>');await page.addScriptTag({content:client});
 const ids=[];
 for(const [scope,overrideId] of [['workspace-','close'],['editor-','close'],['editor-',''],['','fixed'],['workspace-','close']]){
  await page.evaluate(o=>displayIds(o),{scope,overrideId});
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  ids.push({scope,overrideId,expected:await page.locator('[data-name]').evaluateAll(nodes=>nodes.map(n=>n.id))});
 }
 console.log(ids[0]);
 fs.writeFileSync(path.join(dir,'ids.json'),JSON.stringify(ids,null,2));
 await page.close();
 for(const dark of [false,true]){
  const scope=dark?'editor-':'workspace-',html=renderReference(scope,dark);
  assert.equal(html,renderReference(scope,dark));
  const file=path.join(dir,dark?'dark':'light');
  fs.writeFileSync(file+'.html',html.replace('</body>',()=>'<script>'+client.replaceAll(/<\/script/gi,'<\\/script')+'</script></body>'));
  const p=await browser.newPage({viewport:{width:500,height:340}});
  const errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.setContent(html);
  const inspect=()=>p.evaluate(()=>({
   state:document.querySelector('section').dataset.status,
   ids:Array.from(document.querySelectorAll('[id]'),n=>n.id).sort(),
   label:document.querySelector('label').htmlFor===document.querySelector('input').id,
   color:getComputedStyle(document.querySelector('button')).backgroundColor,
   rules:Array.from(document.querySelectorAll('style[data-make-styles-bucket]'),el=>el.sheet.cssRules.length).reduce((a,b)=>a+b,0)
  }));
  const before=await inspect();
  await p.evaluate(()=>window.initialInput=document.querySelector('input'));
  await p.addScriptTag({content:client});
  await p.waitForSelector('[data-status=ready]',{timeout:3000});
  const after=await inspect();
  const health=await p.evaluate(()=>({same:initialInput===document.querySelector('input'),errors:reference.errors,cache:Object.keys(reference.renderer.insertionCache).length}));
  console.log(scope,before.rules,after.rules,health);
  assert.equal(before.state,'server');assert(before.rules>0&&before.label&&health.same&&health.cache>0);
  assert.deepEqual({...before,state:'ready'},after);
  assert.equal(new Set(after.ids).size,after.ids.length);assert(after.ids.some(s=>s.startsWith(scope+'heading-')));
  await p.locator('input').fill('Studio');await p.getByText('Save',{exact:true}).click();
  await p.getByText('Saved Studio',{exact:true}).waitFor({timeout:2000});
  await p.locator('button').last().click();await p.waitForTimeout(350);
  const swapped=await inspect();assert.notEqual(after.color,swapped.color);
  assert.deepEqual(health.errors,[]);assert.deepEqual(errors,[]);
  await p.goto(require('node:url').pathToFileURL(file+'.html').href);
  await p.waitForSelector('[data-status=ready]',{timeout:3000});
  assert.deepEqual(await inspect(),after);
  assert.deepEqual(await p.evaluate(()=>reference.errors),[]);
  assert.deepEqual(errors,[]);
  report.push({scope,before,after,health,swapped});await p.close();
 }
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(report,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
