const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  entryPoints:['spin-button.jsx'], bundle:true, write:false, minify:true
}).outputFiles[0].text

async function run() {
  const root = '../../target/spin-states'
  fs.mkdirSync(root, {recursive:true})
  const browser = await chromium.launch({channel:'chrome', headless:true})
  const report = {version, browser:browser.version(), cases:{}}
  try {
    for (const scheme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({viewport:{width:288,height:432}, deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(value => window.scheme = value, scheme)
      await page.addScriptTag({content:code})
      const first = page.locator('.fui-SpinButton').first()
      await first.waitFor()
      async function sample(state) {
        const key = [scheme,scale,state].join('-')
        const hashes = await capture(page, root+'/'+key+'.png',{store:root+'/frames'})
        const styles = await first.evaluate(el => {
          const border = getComputedStyle(el,'::before')
          const focus = getComputedStyle(el,'::after')
          const up = getComputedStyle(el.querySelector('button'))
          return {top:border.borderTopColor, bottom:border.borderBottomColor,
            focus:focus.borderBottomColor, transform:focus.transform, button:up.backgroundColor,
            glyph:up.color, focused:el.contains(document.activeElement), value:el.querySelector('input').value}
        })
        report.cases[key] = {hashes, styles}
        console.log(key, JSON.stringify(styles))
      }
      await page.keyboard.press('Tab')
      await sample('focus')
      await page.reload()
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(value => window.scheme = value, scheme)
      await page.addScriptTag({content:code})
      await first.waitFor()
      await page.mouse.move(252,16)
      await sample('arrow')
      await page.mouse.move(110,24)
      await sample('hover')
      await page.mouse.down()
      await sample('press')
      await page.mouse.up()
      await page.close()
    }
    fs.writeFileSync('../../target/spin-states-react.json', JSON.stringify(report,null,2)+'\n')
  } finally { await browser.close() }
}
run().catch(error => {console.error(error); process.exitCode=1})
