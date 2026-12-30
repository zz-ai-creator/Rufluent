const assert=require('node:assert/strict')
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const code=require('esbuild').buildSync({entryPoints:['spinner_delay.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage()
    await page.setContent('<!doctype html><body>')
    await page.clock.install({time:new Date('2025-01-01T00:00:00Z')})
    await page.clock.pauseAt(new Date('2025-01-01T00:01:00Z'))
    await page.addScriptTag({content:code})
    await page.waitForSelector('button')
    const timeline=[]
    const frame=async(expected,focus)=>{
      const saving=await page.getByRole('progressbar',{name:'Saving'}).count()
      const active=await page.evaluate(()=>document.activeElement.textContent)
      const rings=await page.locator('.fui-Spinner__spinner').count()
      timeline.push({saving,active,rings})
      assert.deepEqual([saving,active,rings],[expected,focus,1+expected])
    }
    const press=k=>page.keyboard.press(k)
    await press('Tab')
    await press('Enter')
    await page.clock.runFor(249)
    await frame(0,'Toggle')
    await press('Enter')
    await page.clock.runFor(1)
    await frame(0,'Toggle')
    await press('Enter')
    await page.clock.runFor(249)
    await frame(0,'Toggle')
    await page.clock.runFor(1)
    await frame(1,'Toggle')
    await press('Tab')
    await frame(1,'After')
    await press('Enter')
    await frame(0,'After')
    const dir=fs.mkdtempSync('../../target/rust/spinner-delay-web-')
    fs.writeFileSync(dir+'/timeline.json',JSON.stringify({browser:browser.version(),timeline},null,2))
    console.log(dir)
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
