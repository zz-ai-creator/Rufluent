const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  entryPoints:['icon_targets.jsx'], bundle:true, write:false,
}).outputFiles[0].text
const actions = [
  ['start'], ['Tab'], ['Tab'], ['Tab'], ['Tab'], ['Space'],
  ['move',[170,46]], ['down',[170,46]], ['up',[170,46]],
  ['click',[210,46]], ['click',[166,46]], ['click',[215,46]], ['move',[436,180]],
]

async function inspect(page, cdp) {
  const dom = await page.evaluate(() => {
    function box(el) {
      if (!el) return null
      const {x,y,width,height} = el.getBoundingClientRect()
      return [x,y,width,height]
    }
    function font(el) {
      if (!el) return null
      const css = getComputedStyle(el)
      return {
        family:css.fontFamily, size:parseFloat(css.fontSize), weight:Number(css.fontWeight),
        lineHeight:css.lineHeight === 'normal' ? null : parseFloat(css.lineHeight),
      }
    }
    const buttons = [...document.querySelectorAll('button')].map(el => {
      const icon = el.querySelector('.fui-Button__icon')
      return {
        label:el.getAttribute('aria-label') ?? el.textContent,
        box:box(el), icon:box(icon), svg:box(el.querySelector('svg')), font:font(el), iconFont:font(icon),
        focused:el === document.activeElement, hover:el.matches(':hover'), active:el.matches(':active'),
      }
    })
    const groups = [...document.querySelectorAll('.group')].map(el => {
      const icon = el.querySelector('.icon')
      const text = el.querySelector('.label')
      return {
        label:text.textContent, box:box(el), icon:box(icon), svg:box(icon.querySelector('svg')),
        text:box(text), font:font(text), iconFont:font(icon),
      }
    })
    const hits = Number(document.getElementById('hits').textContent.match(/^Hits (\d+)$/)[1])
    return {buttons, groups, hits}
  })
  const {nodes} = await cdp.send('Accessibility.getFullAXTree')
  const ax = nodes.filter(n => !n.ignored && ['button','image','StaticText'].includes(n.role.value))
    .map(n => ({
      role:n.role.value, name:n.name?.value ?? null, value:n.value?.value ?? null,
      focused:n.properties?.find(p => p.name === 'focused')?.value.value ?? false,
    }))
  return {...dom, ax}
}

async function run() {
  fs.mkdirSync('../../target/rust', {recursive:true})
  const root = fs.mkdtempSync('../../target/rust/icon-targets-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,1.25,1.5,2]) {
      const key = theme + '-' + scale
      const page = await browser.newPage({
        offline:true, locale:'en-US', viewport:{width:448, height:192},
        deviceScaleFactor:scale, reducedMotion:'reduce',
      })
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#hits')
      const cdp = await page.context().newCDPSession(page)
      const states = []
      for (const [index, [action, at = null]] of actions.entries()) {
        if (action === 'move') await page.mouse.move(...at)
        else if (action === 'down') await page.mouse.down()
        else if (action === 'up') await page.mouse.up()
        else if (action === 'click') await page.mouse.click(...at)
        else if (action !== 'start') await page.keyboard.press(action)
        const hashes = await capture(page, root+'/'+key+'-'+index+'.png', {store:root+'/frames'})
        const state = await inspect(page, cdp)
        assert.equal(state.buttons.length, 5)
        assert.equal(state.groups.length, 2)
        states.push({action, at, hashes, ...state})
      }
      fs.writeFileSync(root+'/'+key+'.json', JSON.stringify({version, browser:browser.version(), states}))
      console.log(key, states.length, states.map(s => s.hits).join(','))
      await page.close()
    }
  } finally {
    await browser.close()
  }
}
run().catch(error => { console.error(error); process.exitCode = 1 })
