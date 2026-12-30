const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['picker_palette.jsx'], bundle:true, write:false}).outputFiles[0].text
const viewport = {width:392, height:286}

function read(page) {
  return page.evaluate(() => {
    const rect = el => {
      const {x,y,width,height} = el.getBoundingClientRect()
      return [x,y,width,height]
    }
    const trigger = document.querySelector('[role=combobox]')
    const list = document.getElementById(trigger.getAttribute('aria-controls'))
    const rows = [...list.querySelectorAll('[role=option]')].map(row => {
      const css = getComputedStyle(row)
      const media = row.querySelector('.fui-TagPickerOption__media')
      const detail = row.querySelector('.fui-TagPickerOption__secondaryContent')
      return {box:rect(row), text:row.textContent, disabled:row.getAttribute('aria-disabled')==='true',
        selected:row.getAttribute('aria-selected'), current:row.id===trigger.getAttribute('aria-activedescendant'),
        fg:css.color, bg:css.backgroundColor, media:media && rect(media), detail:detail && rect(detail)}
    })
    return {trigger:rect(trigger), focused:trigger===document.activeElement, list:rect(list), rows}
  })
}

async function run() {
  const root = fs.mkdtempSync('../../target/rust/picker-palette-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale, states = []
      const page = await browser.newPage({offline:true, locale:'en-US', viewport,
        deviceScaleFactor:scale, reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=combobox]')
      let actions = []
      async function record(name) {
        await settle(page)
        const dom = await read(page)
        const hashes = await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        assert.deepEqual(await read(page),dom)
        states.push({name,actions,hashes,...dom})
        actions = []
      }
      for (const key of ['Tab','Enter','ArrowDown']) {
        await page.keyboard.press(key)
        actions.push({key})
        if (key !== 'Tab') await record(key)
      }
      for (const [index, row] of states[0].rows.entries()) {
        const [x,y,w,h] = row.box
        const p = [x+w/2,y+h/2], away = [4,4]
        await page.mouse.move(...p)
        actions.push({pointerMove:p})
        await record('hover'+index)
        await page.mouse.down()
        actions.push({pointerDown:p})
        await record('press'+index)
        await page.mouse.move(...away)
        await page.mouse.up()
        actions.push({pointerMove:away},{pointerUp:away})
      }
      await record('leave')
      fs.writeFileSync(root+'/'+key+'.json', JSON.stringify({version,theme,scale,viewport,chrome:browser.version(),states},null,2))
      console.log(key, states.length)
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
