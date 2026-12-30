const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['events.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root = fs.mkdtempSync('../../target/rust/ime-feedback-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]){
      const rows = {}
      for (const id of ['name','rejected','memo']){
        const page = await browser.newPage({offline:true,deviceScaleFactor:scale})
        const cdp = await page.context().newCDPSession(page)
        await page.setContent('<!doctype html><body>')
        await page.evaluate(dark=>window.dark=dark,theme==='dark')
        await page.addScriptTag({content:code})
        const field = page.locator('#'+id)
        await field.focus()
        await page.keyboard.press('Control+a')
        await field.evaluate(el=>{
          window.delivery=[]
          for (const type of ['input','change']) document.querySelector('#form').addEventListener(type,e=>{
            window.delivery.push([type,e.target.value,e.isComposing])
          })
        })
        const record = () => field.evaluate(el=>({
          focus:el===document.activeElement,display:el.value,events:window.delivery,react:window.trace,
        }))
        const states = [await record()]
        for (const text of ['n','ni']){
          await cdp.send('Input.imeSetComposition',{text,selectionStart:text.length,selectionEnd:text.length})
          states.push(await record())
        }
        await cdp.send('Input.insertText',{text:'\u4f60'})
        states.push(await record())
        await page.keyboard.press('Tab')
        states.push(await record())
        rows[id] = states
        await page.close()
      }
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({version,browser:browser.version(),rows},null,2))
    }
  } finally {
    await browser.close()
  }
}
run().catch(error=>{console.error(error);process.exitCode=1})
