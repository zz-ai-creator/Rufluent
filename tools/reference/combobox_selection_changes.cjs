'use strict'

// Run from the project root with the dependencies in tools/reference.
// The single-select editor is remounted between cases, never between actions.
const assert = require('node:assert/strict')
const crypto = require('node:crypto')
const fs = require('node:fs')
const path = require('node:path')
const ref = path.resolve('tools/reference')
const local = require('node:module').createRequire(path.join(ref, 'package.json'))
const root = path.resolve(__dirname, '../../target/rust')
fs.mkdirSync(root, { recursive: true })
const out = fs.mkdtempSync(path.join(root, 'combo-selection-web-'))
process.env.TEMP = process.env.TMP = process.env.TMPDIR = out

const { chromium } = local('playwright-core')
const { settle } = local('./stable.cjs')
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex')
const version = name => local('./node_modules/' + name + '/package.json').version
const versions = {
  react: version('react'), reactDom: version('react-dom'),
  fluent: version('@fluentui/react-components'), combobox: version('@fluentui/react-combobox'),
}
assert.deepEqual(versions, { react: '19.3.1', reactDom: '19.3.1', fluent: '9.75.0', combobox: '9.17.10' })

// Keys 1 and 2 replace the option collection or rerender its parent.
// Keys 3 and 4 remove or rename option B. A # prefix inserts text without keydown.
const suites = {
  evidence: {
    bare: ['b Escape', 'x 2 1 Escape', '#Blue Tab Enter Escape', '#Bl Tab Enter Escape', '#Denim Shift+Tab Tab'],
    initial: ['ArrowDown Escape', 'd Escape', 'd 1 Escape', 'd 2 Escape',
      'd 3 Escape ArrowDown', 'd 4 Escape ArrowDown', '#De 3 Tab', '#De 4 Tab', '#De ArrowDown Enter'],
    managed: ['d Escape', 'd 1 Escape', 'd 3 Escape ArrowDown', 'd 4 Escape ArrowDown',
      '#De Tab', '#Denim Tab', 'd 4 Enter', 'x Escape'],
    seed: ['ArrowDown Escape', 'Control+a d Escape', 'Control+a #De Tab'],
    both: ['Control+a d Escape', 'Control+a #De Tab', 'Control+a d 4 Escape'],
    fixed: ['Control+a #B Tab', 'Control+a #De Tab'],
    free: ['d Escape Tab Tab', '#Blue Tab Tab'],
  },
  idle: {
    initial: ['3 ArrowDown Escape', '4 ArrowDown Escape', 'ArrowDown 4 Escape', 'd 4 Escape 3 ArrowDown Escape'],
    managed: ['3 ArrowDown Escape', '4 ArrowDown Escape', 'ArrowDown 4 Escape', 'd 4 Escape 3 ArrowDown Escape'],
    both: ['4 ArrowDown Escape', 'ArrowDown 4 Escape'],
    bare: ['ArrowDown ArrowDown Enter 4 ArrowDown Escape', 'ArrowDown ArrowDown Enter 3 ArrowDown Escape'],
  },
}

const jsx = `
import React from 'react'
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {Combobox, Option, FluentProvider, webLightTheme} from '@fluentui/react-components'

const blue = ['B']
const kinds = {
  bare: {},
  initial: {defaultSelectedOptions: blue},
  seed: {defaultValue: 'seed'},
  both: {defaultValue: 'seed', defaultSelectedOptions: blue},
  managed: {selectedOptions: blue},
  fixed: {value: 'Blue', selectedOptions: blue},
  free: {freeform: true, defaultSelectedOptions: blue},
}

function Page({name}) {
  const [rev, refresh] = React.useReducer(x => x + 1, 0)
  const [other, rerender] = React.useReducer(x => x + 1, 0)
  const [mode, replace] = React.useState(0)
  const options = React.useMemo(() => [
    <Option key="A" value="A">Amber</Option>,
    mode === 3 ? null : <Option key="B" value="B">{mode === 4 ? 'Berry' : 'Blue'}</Option>,
    <Option key="C" value="C" disabled>Coral</Option>,
    <Option key="D" value="D">Denim</Option>,
  ], [mode, rev])

  const command = event => {
    const key = event.key
    if (!['1', '2', '3', '4'].includes(key)) return
    event.preventDefault()
    event.stopPropagation()
    if (key === '2') return rerender()
    if (key === '3' || key === '4') replace(Number(key))
    refresh()
  }

  return <FluentProvider theme={webLightTheme}>
    <div data-rev={rev} data-other={other} onKeyDownCapture={command}>
      <button id="before">Before</button>
      <Combobox aria-label="Colors" {...kinds[name]} expandIcon={{tabIndex: 0}}
        onOpenChange={(e, d) => window.calls.push([d.open ? 'open' : 'close', e.type])}
        onOptionSelect={(e, d) => window.calls.push(['pick', e.type, d.optionValue, d.selectedOptions])}
        onInput={e => window.calls.push(['input', e.target.value])}>{options}</Combobox>
      <button id="after">After</button>
    </div>
  </FluentProvider>
}

const root = createRoot(document.getElementById('app'))
let epoch = 0
window.reset = name => {
  if (!Object.hasOwn(kinds, name)) throw Error('Unknown initial values')
  window.calls = []
  flushSync(() => root.render(<Page key={++epoch} name={name}/>))
  document.querySelector('#before').focus()
  const el = document.querySelector('input')
  window.state = () => {
    const id = el.getAttribute('aria-activedescendant')
    const active = document.getElementById(id)
    const panel = document.getElementById(el.getAttribute('aria-controls'))
    // A stale ID may outlive a detached panel. Record it separately from the resolved label.
    if (el.getAttribute('aria-expanded') !== String(Boolean(panel))) throw Error('Invalid popup reference')
    if (panel && panel.getAttribute('role') !== 'listbox') throw Error('Missing listbox')
    const owner = document.querySelector('[data-rev]')
    const rows = panel && [...panel.querySelectorAll('[role=option]')]
    for (const row of rows || []) {
      if (!['true', 'false'].includes(row.getAttribute('aria-selected'))) throw Error('Missing selection')
      if ((row.getAttribute('aria-disabled') === 'true') !== (row.textContent === 'Coral')) throw Error('Disabled row')
    }
    return {
      unresolved: Boolean(id && !active), value: el.value, active: active?.textContent ?? null, same: document.querySelector('input') === el,
      checked: rows && rows.filter(x => x.getAttribute('aria-selected') === 'true').map(x => x.textContent),
      options: rows && rows.map(x => x.textContent),
      range: [el.selectionStart, el.selectionEnd],
      focused: document.activeElement.getAttribute('aria-label') || document.activeElement.id,
      rev: owner.dataset.rev, other: owner.dataset.other, calls: window.calls.splice(0),
    }
  }
}
`

async function run() {
  console.log(out)
  const bytes = local('esbuild').buildSync({
    stdin: { contents: jsx, loader: 'jsx', resolveDir: ref }, bundle: true, write: false,
  }).outputFiles[0]
  const browser = await chromium.launch({
    channel: 'chrome', headless: true, downloadsPath: out,
    args: ['--disable-background-networking', '--disable-sync', '--disable-component-update',
      '--disable-breakpad', '--no-first-run', '--host-resolver-rules=MAP * ~NOTFOUND'],
  })
  try {
    assert.match(browser.version(), /^159\./)
    const page = await browser.newPage({
      offline: true, serviceWorkers: 'block', reducedMotion: 'reduce', locale: 'en-US',
      viewport: {width: 480, height: 350}, deviceScaleFactor: 1,
    })
    const errors = [], requests = [], cases = {}
    page.on('pageerror', error => errors.push(String(error)))
    page.on('request', request => requests.push(request.url()))
    await page.route('**/*', route => route.abort())
    await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
    await page.addScriptTag({content: bytes.text})
    for (const [group, suite] of Object.entries(suites)) {
      let index = 0
      for (const [name, sequences] of Object.entries(suite)) {
        for (const sequence of sequences) {
          const key = [group, String(index++).padStart(2, '0'), name].join('-')
          await page.evaluate(n => window.reset(n), name)
          await settle(page)
          const states = []
          for (const action of ['Tab', ...sequence.split(' ')]) {
            if (action.startsWith('#')) await page.keyboard.insertText(action.slice(1))
            else await page.keyboard.press(action)
            await settle(page)
            const state = await page.evaluate(() => window.state())
            assert(state.same, key)
            states.push({action, ...state})
          }
          cases[key] = {name, states}
        }
      }
    }
    await page.close()
    assert.deepEqual(errors, [])
    assert.deepEqual(requests, [])
    assert.equal(Object.keys(cases).length, 44)
    assert.equal(Object.values(cases).reduce((n, c) => n + c.states.length, 0), 189)
    const report = {
      browser: browser.version(), ...versions, profile: 'light-1', probe: sha(fs.readFileSync(__filename)),
      stable: sha(fs.readFileSync(path.join(ref, 'stable.cjs'))),
      lock: sha(fs.readFileSync(path.join(ref, 'package-lock.json'))),
      bundle: sha(bytes.contents), requests, errors, cases,
    }
    fs.writeFileSync(path.join(out, 'reference.json'), JSON.stringify(report, null, 2) + '\n')
    console.log(report.browser, report.fluent, '44 cases, 189 states')
  } finally {
    await browser.close()
  }
}

run().catch(error => { console.error(error); process.exitCode = 1 })
