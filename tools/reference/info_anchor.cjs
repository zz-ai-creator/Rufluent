const fs = require('node:fs')
const assert = require('node:assert/strict')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const viewport = { width: 480, height: 400 }
const script = require('esbuild').buildSync({
  stdin: { loader:'jsx', resolveDir:process.cwd(), contents:`
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {InfoButton, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'
    const theme = window.dark ? webDarkTheme : webLightTheme
    createRoot(document.querySelector('#app')).render(
      <FluentProvider theme={theme} style={{height:400}}>
        {['ltr','rtl'].map(dir => <FluentProvider key={dir} dir={dir} theme={theme}
          style={{position:'absolute',left:dir==='ltr'?86:336,top:4,display:'flex',flexDirection:'column',alignItems:'center',gap:76,width:56}}>
          {[undefined,16,48,undefined].map((width,i) =>
            <InfoButton key={i} style={{width}} aria-label={dir+i} info="Details"
              size={i===3?'large':'medium'}/>)}
        </FluentProvider>)}
      </FluentProvider>)
  ` },bundle:true,write:false
}).outputFiles[0].text

async function run() {
  assert.equal(version,'9.75.0')
  const root = fs.mkdtempSync('../../target/rust/info-anchor-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]) {
      const key = theme+'-'+scale, states = []
      const page = await browser.newPage({offline:true,viewport,deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v, theme==='dark')
      await page.addScriptTag({content:script})
      await page.waitForSelector('.fui-InfoButton')
      for(let i=0; i<8; i++) {
        await page.keyboard.press('Tab')
        await page.keyboard.press('Enter')
        await page.waitForSelector('[role=note]', {timeout:3000})
        await settle(page)
        const box = await page.evaluate(() => {
          const rect = el => { const {x,y,width,height}=el.getBoundingClientRect(); return {x,y,width,height} }
          const note = document.querySelector('[role=note]')
          const anchor = document.querySelector('button[aria-expanded=true]')
          return { name:anchor.getAttribute('aria-label'), button:rect(anchor), note:rect(note),
            arrow:rect(note.querySelector('div')), focus:document.activeElement===note }
        })
        assert.equal(box.name,(i<4?'ltr':'rtl')+i%4)
        assert(box.focus)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
        states.push({...box,hashes})
        await page.keyboard.press('Escape')
        await settle(page)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),scale,theme,states}))
      console.log(key,states.length)
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e); process.exitCode=1})
