// Run in tools/reference. An optional output parent must be under target/rust.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const local = require('node:module').createRequire(path.resolve('spin_bindings.cjs'))
const base = path.resolve('../../target/rust')
const output = path.resolve(process.argv[2] || base)
const relative = path.relative(base, output)
assert(!relative.startsWith('..') && !path.isAbsolute(relative))
fs.mkdirSync(output, {recursive:true})
const root = fs.mkdtempSync(path.join(output, 'spin-bindings-web-'))
console.log(root)
process.env.TEMP = process.env.TMP = process.env.TMPDIR = root
fs.copyFileSync(__filename, path.join(root, 'source.cjs'))
const {chromium} = local('playwright-core')
const {settle} = local('./stable.cjs')
const version = local('@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')

// The last field is the binding policy. Uncontrolled rows receive defaultValue only.
const fields = [
  ['Rejected', 1.25, 1, 9, 'reject'],
  ['Accepted', 1.25, 1, 9, 'accept'],
  ['Rewritten', 1.25, 1, 9, 'rewrite'],
  ['LocalText', 1.25, 1, 9, 'local'],
  ['LocalStep', 1.25, 1, 9, 'local'],
  ['Exact', 1, 1, 9, 'reject'],
  ['Positive', 1.5, 1, 2, 'reject'],
  ['Negative', -1.5, -9, -1, 'reject'],
  ['SameBound', 1.75, 1.75, 9, 'reject'],
]
const edit = text => [{replace:'8'}, {replace:text}, {key:'Enter'}]
const keys = (...keys) => keys.map(key => ({key}))
const plan = [
  [{start:true}, {focus:'Rejected'}, ...keys('Home','Home'), ...edit('1'),
    {replace:'1.25'}, ...keys('Enter','Enter'), {replace:'8'}, {replace:'1'}],
  [...keys('Home','Home'), ...edit('1'), ...keys('ArrowUp','Home')],
  [...keys('Home','Home'), ...edit('1'), ...keys('Home')],
  [{replace:'1.25'}, ...keys('Enter'), ...edit('1'), ...keys('Home')],
  keys('Home','Home','ArrowUp','Home'),
  [...keys('Home'), ...edit('1')],
  keys('End','End','ArrowDown'),
  keys('End','End','ArrowDown'),
  keys('Home','ArrowDown','ArrowUp'),
].flatMap((row, i) => [...row, ...keys('Tab')].map(action => ({name:fields[i][0], action})))

const jsx = `
import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, SpinButton, webLightTheme, webDarkTheme} from '@fluentui/react-components'

window.requests = []
function App() {
  const [accepted, accept] = React.useState(1.25)
  const [rewritten, rewrite] = React.useState(1.25)
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
      style={{display:'flex', flexDirection:'column', gap:8, padding:16}}>
    {window.fields.map(([name, start, min, max, policy]) => {
      const value = policy === 'accept' ? accepted : policy === 'rewrite' ? rewritten : start
      const binding = policy === 'local' ? {defaultValue:start} : {value}
      return <SpinButton key={name} input={{id:name}} aria-label={name}
        {...binding} min={min} max={max} step={1} precision={0}
        onChange={(e, data) => {
          window.requests.push({name, type:e.type, value:data.value ?? null, text:data.displayValue ?? null})
          if (policy === 'accept') accept(data.value ?? Number(data.displayValue))
          if (policy === 'rewrite') rewrite(data.value === undefined ? Number(data.displayValue) : data.value + 0.375)
        }}/>
    })}
    <button type="button" aria-label="Done">Done</button>
    <span id="accepted">{accepted}</span><span id="rewritten">{rewritten}</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<App/>)
`
const code = local('esbuild').buildSync({
  stdin:{contents:jsx, resolveDir:process.cwd(), loader:'jsx'}, bundle:true, write:false,
}).outputFiles[0].text

async function observe(page, cdp) {
  await settle(page)
  const row = await page.evaluate(() => {
    const inputs = [...document.querySelectorAll('input')].map(el => {
      const raw = el.getAttribute('aria-valuenow')
      if (raw !== el.ariaValueNow) throw Error('aria-valuenow and IDL differ')
      const focused = document.activeElement === el
      return {
        name:el.getAttribute('aria-label'), value:el.value, focused, raw,
        text:el.getAttribute('aria-valuetext'), now:raw === null ? null : Number(raw),
        min:Number(el.getAttribute('aria-valuemin')), max:Number(el.getAttribute('aria-valuemax')),
        disabled:[...el.parentElement.querySelectorAll('button')].map(b => b.disabled),
        selection:focused ? [el.selectionStart,el.selectionEnd] : null,
      }
    })
    return {active:document.activeElement.getAttribute('aria-label'),
      accepted:Number(document.getElementById('accepted').textContent),
      rewritten:Number(document.getElementById('rewritten').textContent),
      requests:window.requests.splice(0), inputs}
  })
  const tree = await cdp.send('Accessibility.getFullAXTree')
  const nodes = tree.nodes.filter(n => n.role?.value === 'spinbutton')
  assert.equal(nodes.length, fields.length)
  assert.deepEqual(row.inputs.map(v => v.name), fields.map(f => f[0]))
  row.inputs.forEach((v,i) => {
    assert.equal(v.name, nodes[i].name.value)
    assert.equal(v.disabled.length, 2)
    assert.notEqual(v.raw, null)
    assert(Number.isFinite(v.now))
    v.ax = nodes[i].value?.value ?? null
    v.axText = nodes[i].properties.find(p => p.name === 'valuetext')?.value.value ?? null
  })
  return row
}

async function run() {
  const browser = await chromium.launch({channel:'chrome', headless:true, args:['--disable-background-networking']})
  try {
    const result = {version, browser:browser.version(), fields, plan, states:{}}
    assert.match(result.browser, /^159\./)
    let first
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({offline:true, reducedMotion:'reduce', colorScheme:theme,
        deviceScaleFactor:scale, viewport:{width:600,height:600}})
      const errors = []
      page.on('pageerror', e => errors.push(e.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(data => Object.assign(window, data), {dark:theme === 'dark', fields})
      await page.addScriptTag({content:code})
      await page.getByRole('spinbutton').first().waitFor()
      const cdp = await page.context().newCDPSession(page)
      await cdp.send('Accessibility.enable')
      const rows = result.states[theme+'-'+scale] = []
      for (const {name,action} of plan) {
        if (action.focus) await page.getByRole('spinbutton', {name,exact:true}).focus()
        else if (action.replace) {
          await page.keyboard.press('Control+a')
          await page.keyboard.insertText(action.replace)
        } else if (action.key) await page.keyboard.press(action.key)
        else assert.equal(action.start, true)
        const row = await observe(page, cdp)
        assert(row.requests.every(req => req.name === name))
        rows.push(row)
      }
      await page.close()
      fs.writeFileSync(path.join(root, 'reference.json'), JSON.stringify(result,null,2))
      assert.deepEqual(errors, [])
      console.log(result.browser, theme, scale, rows.length, 'observations', rows.flatMap(r => r.requests).length, 'requests')
      if (first) assert.deepEqual(rows, first)
      first ??= rows
    }
  } finally {
    await browser.close()
  }
}
run().catch(error => { console.error(error); process.exitCode = 1 })
