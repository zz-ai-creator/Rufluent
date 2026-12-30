const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['events.jsx'], bundle:true, write:false}).outputFiles[0].text

async function run() {
  const root = fs.mkdtempSync('../../target/rust/editing-keys-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({offline:true, deviceScaleFactor:scale})
      const cdp = await page.context().newCDPSession(page)
      await page.setContent('<!doctype html><body>')
      await page.evaluate(dark=>window.dark=dark, theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#name')
      const rows = []
      for (const id of ['name','memo']) {
        const field = page.locator('#'+id)
        await field.focus()
        await field.evaluate(el=>{
          window.editKeys = []
          for (const type of ['keydown','keyup']) {
            for (const [node,phase] of [[el.parentElement,'wrapper'],[document.querySelector('#form'),'form']]) {
              node.addEventListener(type, event=>{
                if (event.target!==el || !event.key.startsWith('Arrow')) return
                if (phase==='wrapper' && el.id==='memo' && event.isComposing) event.preventDefault()
                window.editKeys.push([phase,event.type,event.key,event.target.id,event.currentTarget===node,
                  event.isComposing,event.cancelable,event.defaultPrevented,event.bubbles])
              })
            }
          }
        })
        await page.keyboard.press('ArrowLeft')
        await cdp.send('Input.imeSetComposition',{text:'ni',selectionStart:2,selectionEnd:2})
        const snapshot = () => field.evaluate(el=>({
          active:document.activeElement.id,display:el.value,selection:[el.selectionStart,el.selectionEnd],
          delivered:window.editKeys.length,
        }))
        const preedit = [await snapshot()]
        await page.keyboard.press('ArrowRight')
        preedit.push(await snapshot())
        assert.deepEqual(preedit,[4,8].map(delivered=>({active:id,display:'ni',selection:[2,2],delivered})))
        await cdp.send('Input.insertText',{text:'\u4f60'})
        await page.keyboard.press('ArrowLeft')
        const row = await field.evaluate(el=>({id:el.id,active:document.activeElement.id,value:el.value,
          selection:[el.selectionStart,el.selectionEnd],events:window.editKeys}))
        const expected = []
        for (const composing of [false,true,false]) for (const type of ['keydown','keyup']) {
          for (const phase of ['wrapper','form']) expected.push([phase,type,
            composing?'ArrowRight':'ArrowLeft',id,true,composing,true,composing && id==='memo',true])
        }
        assert.deepEqual(row,{id,active:id,value:'\u4f60',selection:[0,0],events:expected})
        rows.push({...row,preedit})
      }
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({version,browser:browser.version(),rows},null,2))
      await page.close()
    }
  } finally {
    await browser.close()
  }
}
run().catch(error=>{console.error(error);process.exitCode=1})
