const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['carousel_widths.jsx'], bundle:true, write:false}).outputFiles[0].text
const actions = ["start","Tab","Tab","ArrowRight","Enter",348,408,"Shift+Tab","Shift+Tab","Enter","Tab","Tab","ArrowLeft","Enter",348,408,"End","Enter","Home","Enter"]

async function collect(page) {
  return page.evaluate(() => {
    const boxes = [...document.querySelectorAll('.fui-Button,[class*="fui-Carousel"]')].map(node => {
      const {x, y, width, height} = node.getBoundingClientRect()
      return {x, y, width, height, cls:node.classList[0], label:node.getAttribute('aria-label'),
        role:node.getAttribute('role'), inert:node.inert, hidden:node.getAttribute('aria-hidden'),
        transform:getComputedStyle(node).transform}
    })
    return {boxes, dir:document.querySelector('.fui-FluentProvider').dir,
      history:document.querySelector('#log').textContent, width:innerWidth}
  })
}

async function run() {
  const root = fs.mkdtempSync('../../target/rust/carousel-widths-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true, args:['--run-all-compositor-stages-before-draw']})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale, states = []
      const page = await browser.newPage({locale:'en-US', viewport:{width:408,height:300},
        deviceScaleFactor:scale, reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('[aria-label="Show Four"]')
      const cdp = await page.context().newCDPSession(page)
      for (const [i, action] of actions.entries()) {
        if (typeof action === 'number') await page.setViewportSize({width:action,height:300})
        else if (i) await page.keyboard.press(action)
        if (!i || action === 'Enter' || typeof action === 'number') await page.waitForTimeout(1800)
        await settle(page)
        await page.evaluate(() => { window.same = 0; window.prev = null })
        await page.waitForFunction(() => {
          const pos = [...document.querySelectorAll('[role=tabpanel]')].map(e => e.getBoundingClientRect().x).join()
          window.same = pos === window.prev ? window.same + 1 : 0
          window.prev = pos
          return window.same >= 6
        })
        const dom = await collect(page)
        const hashes = await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
        assert.deepEqual(await collect(page),dom)
        const {nodes} = await cdp.send('Accessibility.getFullAXTree')
        const ax = nodes.filter(n => !n.ignored && ['region','group','tabpanel','tablist','tab','button'].includes(n.role.value))
          .map(n => ({role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p => [p.name,p.value.value]))}))
        states.push({action,...dom,hashes,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      console.log(key,states.length)
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e => {console.error(e);process.exitCode = 1})
