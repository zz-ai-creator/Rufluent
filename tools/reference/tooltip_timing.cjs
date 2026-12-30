const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const code=require('esbuild').buildSync({entryPoints:['tooltips.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tooltip-time-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage({viewport:{width:600,height:260}})
    await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
    await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
    await page.addScriptTag({content:code})
    await page.waitForSelector('button')
    await page.clock.pauseAt(new Date('2026-01-01T00:01:00Z'))
    const steps=[]
    async function check(action,expected){
      if(Array.isArray(action))await page.mouse.move(...action)
      else if(typeof action==='number')await page.clock.runFor(action)
      else await page.keyboard.press(action)
      const observed=await page.evaluate(()=>window.changes.join(''))
      steps.push({action,observed})
      fs.writeFileSync(root+'/timing.json',JSON.stringify({chrome:browser.version(),steps},null,2))
      assert.equal(observed,expected)
    }
    await check([112,126],'')
    await check(249,'')
    await check(1,'Save+')
    await check([12,12],'Save+')
    await check(249,'Save+')
    await check(1,'Save+Save-')
    await check([112,126],'Save+Save-')
    await check(250,'Save+Save-Save+')
    await check([232,126],'Save+Save-Save+')
    await check(16,'Save+Save-Save+Copy+Save-')
    await check('Escape','Save+Save-Save+Copy+Save-Copy-')
    await check(300,'Save+Save-Save+Copy+Save-Copy-')
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
