const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const rtl=process.argv.includes('--rtl');
const dir=path.resolve(__dirname,rtl?'../.local/search-rtl':'../.local/search');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'search.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const p=await browser.newPage({viewport:{width:792,height:300}});
 p.setDefaultTimeout(3000);
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 const input=p.locator('input');
 await input.first().waitFor();
 for(const dark of [false,true])for(const appearance of ['outline','underline','filled-lighter','filled-darker']){
  await p.evaluate(args=>show(...args),[dark,appearance,rtl]);await p.waitForTimeout(170);
  const name=[+dark,appearance].join('-');
  await p.screenshot({path:path.join(dir,name+'.png')});
  assert.equal(await input.count(),15);
  for(const i of [1,6,11,8,5]){
    await input.nth(i).focus();
    const icon=p.locator('.fui-SearchBox__dismiss').nth(i);
    assert(await icon.isVisible());
    assert.deepEqual(await input.nth(i).evaluate(x=>[...x.parentNode.querySelectorAll('svg')].map(n=>n.getAttribute('viewBox'))),['0 0 20 20','0 0 20 20']);
  }
  await input.nth(6).focus();await p.waitForTimeout(250);
  await p.screenshot({path:path.join(dir,'focus-'+name+'.png')});
  await input.nth(6).blur();await p.waitForTimeout(150);
 }
 await input.nth(6).focus();await p.keyboard.press('Escape');
 assert.equal(await input.nth(6).inputValue(),'');
 await p.keyboard.type('a');
 await p.locator('.fui-SearchBox__dismiss').nth(6).click();
 assert(await input.nth(6).evaluate(x=>x===document.activeElement&&x.value===''));
 await p.keyboard.type('b');
 await input.nth(8).focus();
 await p.locator('.fui-SearchBox__dismiss').nth(8).click({force:true});
 await p.keyboard.press('Escape');
 assert.equal(await input.nth(8).inputValue(),'Read only');
 assert(await input.nth(7).isDisabled());
 await input.nth(5).focus();
 await p.locator('.fui-SearchBox__dismiss').nth(5).click();
 await p.keyboard.press('Escape');
 assert.deepEqual(await p.evaluate(()=>edits),['','a','','b','']);
 }finally{await browser.close()}
})();
