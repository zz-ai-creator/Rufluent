// Run from tools/reference. Only the generated keyboard traces use disk storage.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const local = require('node:module').createRequire(path.resolve('spins.jsx'))
const output = path.resolve(process.argv[2] || '../../target/rust')
const within = path.relative(path.resolve('../../target/rust'), output)
assert(!within.startsWith('..') && !path.isAbsolute(within))
const root = fs.mkdtempSync(path.join(output, 'spin-keys-web-'))
console.log(root)
process.env.TEMP = process.env.TMP = process.env.TMPDIR = root
const {chromium} = local('playwright-core')
const version = local('@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = local('esbuild').buildSync({entryPoints:['spins.jsx'], bundle:true, write:false}).outputFiles[0].text
const keys = ['ArrowUp','ArrowDown','PageUp','PageDown','End','ArrowUp','Home','ArrowDown','Enter','Escape']
const labels = ['Quantity','Read only']

async function run() {
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    let first
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({viewport:{width:272,height:512},deviceScaleFactor:scale,offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      await page.evaluate(async () => {
        await document.fonts.ready
        window.events = []
        window.state = el => ({
          value:el.value,
          active:document.activeElement.getAttribute('aria-label'),
          selection:[el.selectionStart,el.selectionEnd]
        })
        for (const type of ['keydown','keyup']) {
          document.addEventListener(type, e => {
            if (e.key === 'ArrowLeft') return
            window.events.push({
              phase:e.type, key:e.key, target:e.target.getAttribute('aria-label'),
              bubbles:e.bubbles, cancelable:e.cancelable, prevented:e.defaultPrevented,
              ...window.state(e.target)
            })
          }, false)
        }
      })
      const rows = []
      for (const label of labels) {
        const input = page.locator('input[aria-label="'+label+'"]')
        await input.focus()
        await page.keyboard.press('ArrowLeft')
        const initial = await input.evaluate(el => window.state(el))
        assert.deepEqual(initial,{active:label,value:label==='Quantity'?'2':'3',selection:[0,0]})
        for (const key of keys) for (const phase of ['keydown','keyup']) {
          await page.keyboard[phase==='keydown'?'down':'up'](key)
          const row = await input.evaluate(el => ({events:window.events.splice(0),after:window.state(el)}))
          assert.equal(row.events.length,1)
          const [event] = row.events
          assert.equal(event.key,key)
          assert.equal(event.phase,phase)
          assert.equal(event.target,label)
          assert.equal(event.active,label)
          assert.equal(row.after.active,label)
          assert.equal(event.cancelable,true)
          assert.equal(event.bubbles,true)
          assert.equal(event.prevented,label==='Quantity' && phase==='keydown' && ['PageUp','PageDown'].includes(key))
          rows.push({event,after:row.after})
        }
      }
      if (first) assert.deepEqual(rows,first)
      else first = rows
      const id = theme+'-'+scale
      fs.writeFileSync(path.join(root,id+'.json'),JSON.stringify({version,browser:browser.version(),theme,scale,rows},null,2))
      console.log(id,rows.length,rows.filter(r=>r.event.prevented).map(r=>r.event.key))
      await page.close()
    }
  } finally {
    await browser.close()
  }
}
run().catch(e=>{console.error(e);process.exitCode=1})
