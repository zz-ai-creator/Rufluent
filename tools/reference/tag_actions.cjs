const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const code=require('esbuild').buildSync({entryPoints:['tag_actions.jsx'],bundle:true,write:false}).outputFiles[0].text
const version=require('./node_modules/@fluentui/react-components/package.json').version
const keys=['Tab','Tab','ArrowRight','ArrowRight','Delete','Enter','End','Backspace','End','Space','Tab','Shift+Tab','Home','Delete']
async function run(){
  const out=fs.mkdtempSync('../../target/rust/tag-actions-')
  console.log(out)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    let baseline
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({offline:true,deviceScaleFactor:scale,viewport:{width:480,height:320},reducedMotion:'reduce'})
      const cdp=await page.context().newCDPSession(page)
      await cdp.send('Accessibility.enable')
      const sample=async()=>{
        await page.goto('about:blank')
        await page.setContent('<!doctype html><body><div id="app"></div></body>')
        await page.evaluate(d=>window.dark=d,theme==='dark')
        await page.addScriptTag({content:code})
        await page.waitForSelector('#log')
        const rows=[]
        for(const key of keys){
          await page.keyboard.press(key)
          await settle(page)
          const {nodes}=await cdp.send('Accessibility.getFullAXTree')
          const buttons=nodes.filter(n=>n.role?.value==='button').map(n=>{
            const prop=k=>n.properties.find(p=>p.name===k)?.value.value
            return [n.name.value,!!prop('disabled'),!!prop('focused'),prop('pressed')??null]
          })
          assert.equal(buttons.length,7)
          rows.push({key,buttons,history:await page.locator('#log').textContent()})
        }
        return rows
      }
      const rows=await sample()
      assert.deepEqual(await sample(),rows)
      if(baseline)assert.deepEqual(rows,baseline)
      baseline=rows
      fs.writeFileSync(out+'/'+theme+'-'+scale+'.json',JSON.stringify({version,browser:browser.version(),rows},null,2))
      await page.close()
    }
    console.log(baseline.map(r=>r.buttons.find(b=>b[2])?.[0]))
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
