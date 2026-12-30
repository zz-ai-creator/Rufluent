const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['toolbar_reentry.jsx'], bundle:true, write:false}).outputFiles[0].text
const keys = ['Tab','Tab','ArrowRight','Tab','Enter','Shift+Tab','Shift+Tab','Enter','Tab','Home','ArrowRight','Shift+Tab','Space','Tab','Tab','Space','Shift+Tab','Home','ArrowRight','Tab','Shift+Tab']
async function run() {
  const root = fs.mkdtempSync('../../target/rust/toolbar-reentry-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const profile = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:480,height:360},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=toolbar]')
      const states = []
      for (const key of [null,...keys]) {
        if (key) await page.keyboard.press(key)
        await settle(page)
        const state = await page.evaluate(()=>({
          focus:document.activeElement.matches('button') ? document.activeElement.innerText : null,
          commands:[...document.querySelectorAll('[role=toolbar] button')].map(b=>[b.innerText,b.disabled])
        }))
        states.push({key,...state})
      }
      console.log(profile,states.map(s=>s.focus).join('/'))
      fs.writeFileSync(root+'/'+profile+'.json',JSON.stringify({version,states},null,2))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
