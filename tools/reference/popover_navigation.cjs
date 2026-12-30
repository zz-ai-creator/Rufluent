const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['popovers.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/popovers-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage({viewport:{width:600,height:400},reducedMotion:'reduce'})
    const traces=[]
    for(const keys of [['Tab','Enter','Tab','Tab','Tab'],['Tab','Enter','Shift+Tab','Shift+Tab'],['Tab','Enter','Escape','Tab','Enter','Tab','Tab']]){
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const trace=[]
      for (const key of keys){
        await page.keyboard.press(key)
        await settle(page)
        trace.push(await page.evaluate(()=>[document.activeElement===document.body?null:document.activeElement.textContent,!!document.querySelector('.fui-PopoverSurface')]))
      }
      console.log(trace)
      traces.push({keys,trace})
      await page.goto('about:blank')
    }
    fs.writeFileSync(root+'/navigation.json',JSON.stringify(traces,null,2))
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
