const fs = require('node:fs')
const assert = require('node:assert/strict')
const { chromium } = require('playwright-core')
const { settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({ entryPoints:['menus.jsx'], bundle:true, write:false }).outputFiles[0].text
async function run() {
  const root = fs.mkdtempSync('../../target/rust/menu-search-web-')
  console.log(root)
  const browser = await chromium.launch({ channel:'chrome' })
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({ viewport:{width:400,height:320}, deviceScaleFactor:scale, reducedMotion:'reduce' })
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>{window.dark=d;window.search=true},theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await settle(page)
      const states=[]
      for (const key of ['Tab','Enter','c','c','p','Enter','d','r','x','c','Shift+c','Escape','Enter','p','c','Enter']) {
        await page.keyboard.press(key)
        await settle(page)
        states.push(await page.evaluate(key=>{
          const el = document.activeElement
          return {key, focus:el.getAttribute('aria-label') || el.textContent,
            text:el.textContent, events:window.events.slice(), open:!!document.querySelector('[role=menu]')}
        },key))
      }
      console.log(theme,scale,states.map(s=>s.focus).join('/'),states.at(-1).events)
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
