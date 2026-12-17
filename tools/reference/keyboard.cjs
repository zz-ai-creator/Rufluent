const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const version = JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const groups = JSON.parse(fs.readFileSync('../../examples/events/keyboard.json'))
const bundle = entry => require('esbuild').buildSync({
  entryPoints:[entry], bundle:true, write:false, minify:true
}).outputFiles[0].text
const events = bundle('events.jsx')
const fields = bundle('app.jsx')

async function run(){
  const browser = await chromium.launch({channel:'chrome',headless:true})
  const report = {version,browser:browser.version(),cases:{}}
  try {
    for(const [control,group] of Object.entries(groups)){
      for(const [name,keys] of Object.entries(group)){
        const page = await browser.newPage()
        await page.setContent('<body style="margin:0"><main></main></body>')
        await page.addScriptTag({content:control==='select'?fields:events})
        await page.waitForSelector('input')
        if(control==='select') await page.locator('button').focus()
        if(control==='input') await page.locator('input').click()
        const steps = report.cases[control+'/'+name] = []
        for(const key of keys){
          await page.keyboard.press(key)
          if(control==='select') await page.waitForTimeout(100)
          const state = await page.evaluate(()=>{
            const select = document.querySelector('select')
            const focus = document.activeElement
            return {
              value:(select || document.querySelector('input')).value,
              events:select ? window.events.map(pair=>pair[1]) : window.historyLog,
              focus:focus.getAttribute('aria-label') || focus.innerText,
              open:select?.matches(':open') || false
            }
          })
          steps.push({key,...state})
        }
        await page.close()
      }
    }
    const cases = report.cases
    assert.deepEqual(cases['input/history'].map(step=>step.value),['a','','a'])
    assert.deepEqual(cases['input/history'].at(-1).events,['[a]','[]','[a]'])
    assert.deepEqual(cases['input/noChange'].at(-1).events,[])
    assert.deepEqual(cases['button/reverse'].at(-1).events,['Save'])
    assert.deepEqual(cases['select/reverse'].at(-1).events,['Manual','Auto'])
    fs.mkdirSync('../../.local/m10',{recursive:true})
    fs.writeFileSync('../../.local/m10/keyboard-react.json',JSON.stringify(report,null,2))
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
