const {chromium}=require('playwright-core'),assert=require('node:assert/strict'),path=require('node:path');
const dir=path.resolve(__dirname,'../.local');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:870}});
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route(/^https?:/,route=>route.abort());
  await page.goto(require('url').pathToFileURL(path.join(dir,'official.html')).href);
  const links=page.locator('nav[aria-label=Theme] a');
  assert.equal(await links.count(),8);
  for(let i=0;i<8;i++){
   const link=links.nth(i),name=await link.textContent();
   await link.click();
   await page.locator('nav[aria-label=Theme] a[aria-current=page]').filter({hasText:name}).waitFor();
   await page.waitForTimeout(120);
   const text=await page.locator('main#storybook-docs').innerText();
   console.log(name,text.length,text.slice(0,50).replaceAll('\n',' '));
   assert(text.length>30);
   if(i===2||i===7)await page.screenshot({path:path.join(dir,'official-'+i+'.png')});
  }
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
