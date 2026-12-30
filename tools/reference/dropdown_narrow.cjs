const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  entryPoints:['dropdown_narrow.jsx'], bundle:true, write:false,
}).outputFiles[0].text
const actions = [
  'start', 'Tab', 'Enter', 'Enter', 'Enter', 'Enter', 'Enter', 'wheel',
  'Tab', 'Tab', 'Tab', 'Tab', 'Enter', 'ArrowDown', 'Enter', 'Enter', 'ArrowUp', 'Escape',
]

async function inspect(page, cdp) {
  const dom = await page.evaluate(() => {
    function box(element) {
      const {x, y, width, height} = element.getBoundingClientRect()
      return [x, y, width, height]
    }
    const controls = [...document.querySelectorAll('.fui-Dropdown')].map(root => {
      const button = root.querySelector('[role=combobox]')
      const caption = button.querySelector('.caption')
      const expanded = button.getAttribute('aria-expanded') === 'true'
      const active = document.getElementById(button.getAttribute('aria-activedescendant'))
      return {
        label:button.getAttribute('aria-label'), value:caption.textContent,
        root:box(root), button:box(button), caption:box(caption),
        scrollWidth:caption.scrollWidth, clientWidth:caption.clientWidth,
        arrow:box(button.querySelector('.fui-Dropdown__expandIcon')),
        focused:button === document.activeElement, expanded, active:active?.textContent ?? null,
      }
    })
    const trigger = document.querySelector('[role=combobox][aria-expanded=true]')
    const popup = trigger && document.getElementById(trigger.getAttribute('aria-controls'))
    const listbox = popup && {
      box:box(popup), cssWidth:getComputedStyle(popup).width,
      options:[...popup.querySelectorAll('[role=option]')].map(el => ({
        label:el.textContent, box:box(el), selected:el.getAttribute('aria-selected') === 'true',
      })),
    }
    return {scroll:document.querySelector('.pane').scrollTop, controls, listbox}
  })
  const {nodes} = await cdp.send('Accessibility.getFullAXTree')
  const ax = nodes.filter(n => !n.ignored && ['combobox','button','listbox','option'].includes(n.role.value))
    .map(n => ({role:n.role.value, name:n.name?.value ?? null, value:n.value?.value ?? null}))
  return {...dom, ax}
}

async function run() {
  fs.mkdirSync('../../target/rust', {recursive:true})
  const root = fs.mkdtempSync('../../target/rust/dropdown-narrow-web-')
  console.log(root)
  const scales = [1, 1.25, 1.5]
  if (process.argv.includes('--device-grid')) {
    let expectedBrowser
    for (const scale of scales) expectedBrowser = await collect(root, [scale], 'device', expectedBrowser)
  } else {
    await collect(root, scales, 'logical')
  }
}

async function collect(root, scales, pixelGrid, expectedBrowser) {
  const processScale = pixelGrid === 'device' ? scales[0] : 1
  const args = ['--force-device-scale-factor=' + processScale]
  const browser = await chromium.launch({channel:'chrome', headless:true, args})
  try {
    const browserVersion = browser.version()
    assert(browserVersion)
    if (expectedBrowser !== undefined) assert.equal(browserVersion, expectedBrowser)
    for (const theme of ['light','dark']) for (const scale of scales) {
      const key = theme + '-' + scale
      const page = await browser.newPage({
        locale:'en-US', viewport:{width:736, height:336}, deviceScaleFactor:scale, reducedMotion:'reduce',
      })
      assert.equal(await page.evaluate(() => window.devicePixelRatio), scale)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Dropdown')
      const cdp = await page.context().newCDPSession(page)
      const states = []
      for (const [index, action] of actions.entries()) {
        if (action === 'wheel') {
          await page.mouse.move(18, 186)
          await page.mouse.wheel(0, 32)
          await page.waitForFunction(() => document.querySelector('.pane').scrollTop === 32)
          await page.mouse.move(728, 320)
        } else if (action !== 'start') {
          await page.keyboard.press(action)
        }
        const hashes = await capture(page, root+'/'+key+'-'+index+'.png', {store:root+'/frames'})
        const state = await inspect(page, cdp)
        assert.deepEqual(state.controls.map(c => c.root[2]), [250,180,108,96])
        assert.equal(state.scroll, index >= 7 ? 32 : 0)
        assert.equal(state.controls[3].focused, index >= 11)
        assert.equal(!!state.listbox, [12,13,15,16].includes(index))
        if (state.listbox) {
          const [x,y,w,h] = state.listbox.box
          const {width,height} = page.viewportSize()
          assert.equal(state.listbox.cssWidth, '250px')
          // Keep the transformed DOM rectangle intact. Fluent snaps the origin
          // to physical pixels, which can move the right edge past the viewport.
          const overflow = [Math.max(0,-x),Math.max(0,-y),Math.max(0,x+w-width),Math.max(0,y+h-height)]
          state.listbox.overflow = overflow
          state.listbox.inside = overflow.every(distance => distance === 0)
          assert.deepEqual(state.listbox.options.map(o => o.selected), [index < 14, index >= 14])
          const active = [12,16].includes(index) ? 0 : 1
          assert.equal(state.controls[3].active, state.listbox.options[active].label)
        }
        if (index >= 14) assert(state.controls.every(control => control.value === 'Auto'))
        states.push({action, hashes, ...state})
      }
      fs.writeFileSync(root+'/'+key+'.json', JSON.stringify({version, browser:browserVersion, pixelGrid, states}))
      console.log(key, states.length)
      await page.close()
    }
    return browserVersion
  } finally {
    await browser.close()
  }
}
run().catch(error => { console.error(error); process.exitCode = 1 })
