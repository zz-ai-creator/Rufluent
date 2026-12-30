// Use Chrome's own timer queue. A JS fake clock can starve on the short delays.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const { chromium } = require('playwright-core')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const code = require('esbuild').buildSync({entryPoints:['spins.jsx'], bundle:true, write:false}).outputFiles[0].text

async function run() {
  assert.equal(version, '9.75.0')
  const root = fs.mkdtempSync('../../target/rust/spin-nested-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({viewport:{width:272, height:512}, deviceScaleFactor:scale, offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d => window.dark = d, theme === 'dark')
      await page.addScriptTag({content:code})
      const up = page.getByRole('button', {name:'Rejected up', exact:true})
      await up.waitFor({state:'attached'})
      await page.evaluate(() => document.fonts.ready)
      const box = await up.boundingBox()
      const point = [box.x + box.width/2, box.y + box.height/2]
      const cdp = await page.context().newCDPSession(page)
      await cdp.send('Emulation.setVirtualTimePolicy', {policy:'pause'})
      const rows = []
      async function sample(action) {
        const state = await page.evaluate(() => {
          const input = document.querySelector('input[aria-label="Rejected"]')
          return {value:input.value, now:input.ariaValueNow, requests:window.requests.slice()}
        })
        rows.push({action, ...state})
      }
      async function advance(budget) {
        const done = new Promise(resolve => cdp.once('Emulation.virtualTimeBudgetExpired', resolve))
        await cdp.send('Emulation.setVirtualTimePolicy', {policy:'advance', budget})
        await done
        await sample({advanceMs:budget})
      }
      await page.mouse.move(...point)
      for (const times of [[299,301,1337,1339,1341,1343,1345,1347,1349,1351,1361,1363,1401],[299,301]]) {
        await page.mouse.down()
        await sample({pointerDown:point})
        let last = 0
        for (const time of times) {
          await advance(time - last)
          last = time
        }
        await page.mouse.up()
        await sample({pointerUp:point})
        await advance(500)
      }
      fs.writeFileSync(root + '/' + theme + '-' + scale + '.json',
                       JSON.stringify({version, browser:browser.version(), theme, scale, rows}, null, 2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(error => { console.error(error); process.exitCode = 1 })
