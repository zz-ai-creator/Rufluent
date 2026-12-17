const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/breadcrumb-uia');
fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  for(const variant of ['breadcrumb','breadcrumb-icons']){
   const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,variant+'.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
   const page=await browser.newPage({viewport:{width:480,height:240}});
   await page.setContent('<body style="margin:0"><div id="root"></div>');
   await page.addScriptTag({content:code});
   for(const rtl of [false,true]){
    await page.evaluate(rtl=>window.show({scheme:0,rtl}),rtl);
    const nav=page.getByRole('navigation');
    assert.equal(await nav.count(),3);
    const groups=[];
    for(const group of await nav.all()){
     const label=await group.getAttribute('aria-label');
     const children=[];
     for(const item of await group.locator('.fui-BreadcrumbButton').all()){
      const values=await item.evaluate(el=>({
        name:el.getAttribute('aria-label')||el.textContent,
        current:el.getAttribute('aria-current'),link:el.matches('a[href]')
      }));
      const button=group.getByRole(values.link?'link':'button',{name:values.name,exact:true});
      assert.equal(await button.count(),1);
      const enabled=await button.isEnabled();
      const before=await page.evaluate(()=>events.length);
      await item.evaluate(el=>el.click());
      assert.equal(await page.evaluate(()=>events.length),before+Number(enabled));
      children.push({...values,enabled});
     }
     assert.equal(children.length,variant==='breadcrumb'?4:5);
     assert.equal(children.filter(x=>x.current==='page').length,1);
     groups.push({label,children});
    }
    fs.writeFileSync(path.join(dir,variant+'-'+Number(rtl)+'-react.json'),JSON.stringify(groups,null,2));
   }
   await page.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
