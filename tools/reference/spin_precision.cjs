const path = require('node:path')
const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {settle} = require('./stable.cjs')
const version = require('@fluentui/react-components/package.json').version
const jsx = fs.readFileSync(path.join(__dirname, 'spin_precision.jsx'), 'utf8')
const code = require('esbuild').buildSync({
  stdin: {contents:jsx, resolveDir:__dirname, loader:'jsx'}, bundle:true, write:false
}).outputFiles[0].text

async function main() {
  assert.equal(version, '9.75.0')
  const dir = fs.mkdtempSync(path.resolve(__dirname, '../../target/rust/spin-precision-web-'))
  console.log(dir)
  process.env.TMP = process.env.TEMP = process.env.TMPDIR = dir
  fs.writeFileSync(path.join(dir,'source.jsx'), jsx)
  const browser = await chromium.launch({channel:'chrome'})
  try {
    const data = {version, browser:browser.version(), states:{}}
    assert.match(data.browser, /^159\./)
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({offline:true, viewport:{width:360,height:380}, deviceScaleFactor:scale})
      const errors = []
      page.on('pageerror', e => errors.push(e.message))
      await page.setContent('<body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      const inputs = page.getByRole('spinbutton')
      await inputs.first().waitFor()
      assert.equal(await inputs.count(), 7)
      const states = data.states[theme+'-'+scale] = []
      for (let i=0; i<7; ++i) {
        const input = inputs.nth(i)
        await input.focus()
        for (const key of [null,'ArrowUp','ArrowDown']) {
          if (key) await page.keyboard.press(key)
          await settle(page)
          const row = await input.evaluate(e => {
            const now = e.getAttribute('aria-valuenow')
            return [e.getAttribute('aria-label'), e.value, now?.trim() ? Number(now) : null,
              e === document.activeElement]
          })
          assert(Number.isFinite(row[2]))
          states.push(row)
        }
      }
      assert.deepEqual(errors, [])
      assert.deepEqual(states, data.states['light-1'])
      await page.close()
    }
    fs.writeFileSync(path.join(dir,'reference.json'), JSON.stringify(data,null,2))
    console.log(data.states['light-1'])
  } finally { await browser.close() }
}
main().catch(e=>{console.error(e);process.exitCode=1})
