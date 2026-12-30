const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const fs = require('node:fs')
const args = process.argv.slice(2)
const detail = args.includes('--detail')
const replace = args.includes('--replace')
assert.equal(args.length, Number(detail) + Number(replace))
const names = replace ? ['caretCommit','caretCancel','rangeCommit','rangeCancel'] : ['ArrowRight','ArrowDown','Enter','Escape']
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  entryPoints:['comboboxes.jsx'], bundle:true, write:false,
}).outputFiles[0].text

async function run() {
  const kind = detail ? 'detail' : 'combo'
  const root = fs.mkdtempSync('../../target/rust/ime-'+kind+(replace ? '-replace' : '')+'-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const cases = {}
      for (const key of names) {
        const page = await browser.newPage({
          offline:true, reducedMotion:'reduce', deviceScaleFactor:scale, viewport:{width:480,height:520},
        })
        await page.setContent('<!doctype html><div id="app"></div>')
        await page.evaluate(dark=>window.dark=dark, theme==='dark')
        await page.addScriptTag({content:code})
        const cdp = await page.context().newCDPSession(page)
        const field = page.locator('input')
        await field.focus()
        if (detail) await field.evaluate(el=>{
          window.logComposition=[]
          for (const t of ['compositionstart','compositionupdate','beforeinput','input','compositionend','keydown','keyup']) {
            el.addEventListener(t,e=>window.logComposition.push([t,e.inputType,e.data,e.isComposing,e.cancelable,el.value,el.selectionStart,el.selectionEnd,e.key]))
          }
        })
        const record = () => field.evaluate(n=>({
          display:n.value, expanded:n.getAttribute('aria-expanded')==='true',
          history:document.querySelector('#log').textContent, focused:n===document.activeElement,
        }))
        if (replace) {
          await page.keyboard.type('Bl')
          await page.keyboard.press(key.startsWith('range') ? 'Shift+ArrowLeft' : 'ArrowLeft')
        }
        const rows = [await record()]
        const compose = text => cdp.send('Input.imeSetComposition',{
          text,selectionStart:text.length,selectionEnd:text.length,
        })
        if (replace) {
          assert.equal(rows[0].display,'Bl')
          await compose('n')
          rows.push(await record())
          await compose('ni')
          rows.push(await record())
        } else {
          await compose('ni')
          rows.push(await record())
          await page.keyboard.press(key)
          rows.push(await record())
          assert.equal(rows[1].display,'ni')
        }
        if (key.endsWith('Cancel')) await compose('')
        else await cdp.send('Input.insertText',{text:'\u4f60'})
        rows.push(await record())
        if (!replace) assert.equal(rows[3].display,'\u4f60')
        cases[key] = detail ? await page.evaluate(()=>window.logComposition) : rows
        await page.close()
      }
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json', JSON.stringify({version,browser:browser.version(),cases},null,2))
    }
  } finally {
    await browser.close()
  }
}
run().catch(error=>{console.error(error);process.exitCode=1})
