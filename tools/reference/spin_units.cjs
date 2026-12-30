const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['spin_units.jsx'],bundle:true,write:false}).outputFiles[0].text
const actions=['Tab','7 bags','Enter','ArrowUp','noise','Escape','5 kg','Tab',
  '9 px','Enter','12 px','Escape','11 px','Tab','7 m','Enter','ArrowUp','Tab','Shift+Tab','Shift+Tab','Shift+Tab','ArrowDown']
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/spin-units-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:272,height:240},deviceScaleFactor:scale,offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.locator('input').first().waitFor()
      const states=[]
      for(const action of actions){
        if(['7 bags','noise','5 kg','9 px','12 px','11 px','7 m'].includes(action)){
          await page.keyboard.press('Control+a')
          await page.keyboard.type(action)
        }else await page.keyboard.press(action)
        await settle(page)
        states.push(await page.evaluate(action=>({
          action,trace:window.changes.join(''),
          inputs:[...document.querySelectorAll('input')].map(el=>({
            label:el.getAttribute('aria-label'),focused:el===document.activeElement,
            value:el.value,raw:el.getAttribute('aria-valuenow'),text:el.getAttribute('aria-valuetext')
          }))
        }),action))
      }
      assert.equal(states.length,22)
      assert(states.every(s=>s.inputs.length===3))
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
