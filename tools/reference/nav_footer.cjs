const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const code = require('esbuild').buildSync({entryPoints:['nav_footer.jsx'], bundle:true, write:false}).outputFiles[0].text

async function run() {
  assert.equal(version, '9.75.0')
  const out = fs.mkdtempSync('../../target/rust/nav-footer-web-')
  console.log(out)
  const browser = await chromium.launch({channel:'chrome', headless:true, args:['--disable-background-networking']})
  try {
    assert.match(browser.version(), /^159\./)
    for (const theme of ['light','dark']) for (const scale of [1,1.25,1.5,2]) {
      const key = theme + '-' + scale, states = []
      const page = await browser.newPage({viewport:{width:400,height:384}, deviceScaleFactor:scale, reducedMotion:'reduce'})
      const errors = []
      page.on('pageerror', error => errors.push(error.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value => { window.dark = value }, theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=separator]')
      for (const height of [384,604,264,384]) {
        await page.setViewportSize({width:400, height})
        await settle(page)
        const controls = await page.evaluate(() =>
          Array.from(document.querySelectorAll('button,[role=separator],.status'), node => {
            const {x,y,width,height} = node.getBoundingClientRect()
            const style = getComputedStyle(node)
            return {name:node.innerText.trim(), role:node.getAttribute('role') || node.localName,
              grow:style.flexGrow, box:[x,y,width,height]}
          }))
        const file = out + '/' + key + '-' + states.length + '.png'
        states.push({height, controls, hashes:await capture(page,file)})
      }
      assert.deepEqual(errors, [])
      fs.writeFileSync(out+'/'+key+'.json', JSON.stringify({version, browser:browser.version(), theme, scale, states}, null, 2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(error => { console.error(error); process.exitCode = 1 })
