const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const {chromium}=require('playwright-core');
const out=path.resolve(__dirname,'../.local');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const page=await browser.newPage({viewport:{width:1220,height:850}});
 page.setDefaultTimeout(3500);
 const errors=[];
 page.on('pageerror',e=>{console.error(e.message);errors.push(e.message)});
 await page.goto(require('url').pathToFileURL(path.join(out,'theme.html')).href);
 const sections=await page.locator('aside button').allTextContents();
 assert.equal(sections.length,9);
 let total=0;
 for(const name of sections){
  await page.getByRole('button',{name,exact:true}).click();
  if(name==='Theme Designer')continue;
  const count=await page.locator('article .cards .card, article > .panel > .row').count();
  console.log(name,count);
  if(name==='Typography')assert.equal(count,17);else total+=count;
 }
 assert.equal(total,459);
 for(const name of Object.keys(vmUtf8.json(require('node:path').resolve(__dirname,'../catalog/themes.json')).themes)){
  await page.getByLabel('Theme',{exact:true}).selectOption(name);
  const c=await page.locator('main').evaluate(el=>getComputedStyle(el).backgroundColor);
  assert(c.startsWith('rgb'));
 }
 await page.getByLabel('Theme',{exact:true}).selectOption('webLightTheme');
 await page.getByRole('button',{name:'Theme Designer'}).click();
 await page.getByLabel('HEX').fill('#7651cd');
 await page.getByRole('button',{name:'Apply to all pages'}).click();
 assert.equal(await page.locator('select').inputValue(),'customLight');
 await page.screenshot({path:path.join(out,'studio.png')});
 for(const type of ['JSON','CSS','Slint']){
  const promise=page.waitForEvent('download');
  await page.getByText('Export '+type,{exact:true}).click();
  const download=await promise;
  await download.saveAs(path.join(out,download.suggestedFilename()));
 }
 const bundle=JSON.parse(vmUtf8.read(path.join(out,'rufluent.json')));
 assert.equal(Object.keys(bundle.ramp).length,16);
 assert.equal(Object.keys(bundle.dark).length,459);
 assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
