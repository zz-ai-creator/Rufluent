'use strict'

// Isolate React's value restoration from any Fluent input handler.
const assert = require('node:assert/strict')
const { chromium } = require('playwright-core')
const { buildSync } = require('esbuild')

async function main() {
  const contents = `
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {flushSync} from 'react-dom'
    const root = createRoot(document.body.appendChild(document.createElement('div')))
    window.reset = mode => {
      window.trace = []
      const log = (phase, t) => trace.push([phase, t.value, t.selectionStart, t.selectionEnd, t.selectionDirection])
      function Editor() {
        const [value,setValue] = React.useState('A😀BC')
        return <div onInput={e=>log('bubble',e.target)}>
          <input value={value} onInput={e=>log('input',e.target)}
            onChange={e=>{
              if (mode === 'accept') setValue(e.target.value)
              if (mode === 'rewrite') setValue(e.target.value.toUpperCase())
            }} />
        </div>
      }
      flushSync(()=>root.render(<Editor/>))
      const el = document.querySelector('input')
      el.focus()
      el.setSelectionRange(1,4,'backward')
      log('before',el)
      window.record = () => log('after',el)
    }
  `
  const browser = await chromium.launch({channel:'chrome', headless:true,
    args:['--disable-background-networking','--disable-sync','--host-resolver-rules=MAP * ~NOTFOUND']})
  try {
    const page = await browser.newPage()
    const bundle = buildSync({stdin:{contents,loader:'jsx',resolveDir:__dirname},bundle:true,write:false})
    await page.addScriptTag({content:bundle.outputFiles[0].text})
    const cases = {}
    for (const mode of ['reject','accept','rewrite','same']) {
      await page.evaluate(mode=>window.reset(mode),mode)
      for (const text of [mode === 'same' ? '😀B' : 'x', 'y']) {
        await page.keyboard.insertText(text)
        await page.evaluate(()=>window.record())
      }
      const rows = cases[mode] = await page.evaluate(()=>window.trace)
      assert.equal(rows.length,7)
      assert.deepEqual(rows[0],['before','A😀BC',1,4,'backward'])
      for (const i of [1,4]) assert.deepEqual(rows[i].slice(1),rows[i+1].slice(1))
    }
    assert.deepEqual(cases.reject[3].slice(1,4),['A😀BC',5,5])
    assert.equal(cases.reject[4][1],'A😀BCy')
    assert.deepEqual(cases.accept[3].slice(1,4),['AxC',2,2])
    assert.deepEqual(cases.rewrite[3].slice(1,4),['AXC',3,3])
    assert.deepEqual(cases.same[3].slice(1,4),['A😀BC',4,4])
    console.log(JSON.stringify({browser:browser.version(),react:require('react/package.json').version,cases},null,2))
  } finally { await browser.close() }
}
main().catch(err => { console.error(err); process.exitCode=1 })
