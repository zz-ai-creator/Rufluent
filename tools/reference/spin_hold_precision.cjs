const fs = require('node:fs')
const {chromium} = require('playwright-core')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const code = require('esbuild').buildSync({
  stdin: {resolveDir:process.cwd(), loader:'jsx', contents:`
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {SpinButton, FluentProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'
    window.requests = {Step:[], Digits:[]}
    function Field({name}) {
      const [value,setValue] = React.useState(3)
      const [whole,setWhole] = React.useState(false)
      const requests = window.requests[name]
      return <>
        <SpinButton aria-label={name} value={value} step={name==='Step' && whole ? 1 : 0.25}
          precision={name==='Digits' ? (whole ? 0 : 2) : undefined}
          incrementButton={{'aria-label':name+' up'}} decrementButton={{'aria-label':name+' down'}}
          onChange={(e,data)=>{
            if (!requests.length) setTimeout(()=>setWhole(true),150)
            requests.push(data.value)
            setValue(data.value)
          }}/>
        <span>{name} [{requests.join(',')}]</span>
      </>
    }
    createRoot(document.getElementById('app')).render(
      <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
        style={{display:'flex',flexDirection:'column',gap:12,padding:16}}>
        <Field name="Step"/><Field name="Digits"/>
      </FluentProvider>)
  `}, bundle:true, write:false
}).outputFiles[0].text

async function run() {
  const root = fs.mkdtempSync('../../target/rust/spin-precision-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({viewport:{width:320,height:240},deviceScaleFactor:scale,offline:true})
      await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
      await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d => window.dark = d, theme==='dark')
      await page.addScriptTag({content:code})
      const rows = []
      for (const name of ['Step','Digits']) {
        const label = name + (name==='Step' ? ' up' : ' down')
        const button = page.getByRole('button',{name:label,exact:true})
        await button.waitFor({state:'attached'})
        await page.evaluate(()=>document.fonts.ready)
        const box = await button.boundingBox()
        const point = [box.x+box.width/2, box.y+box.height/2]
        async function sample(action) {
          const state = await page.getByRole('spinbutton',{name,exact:true}).evaluate((e,n)=>({
            value:e.value, raw:e.ariaValueNow, requests:window.requests[n].slice()
          }),name)
          rows.push({name,action,...state})
        }
        await page.mouse.move(...point)
        for (const times of [[149,151,299,301,535],[301]]) {
          await page.mouse.down()
          await sample({pointerDown:point})
          let last = 0
          for (const time of times) {
            await page.clock.runFor(time-last)
            await sample({advanceMs:time-last})
            last = time
          }
          await page.mouse.up()
          await sample({pointerUp:point})
          await page.clock.runFor(500)
          await sample({advanceMs:500})
        }
      }
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({version,browser:browser.version(),theme,scale,rows},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(error=>{console.error(error);process.exitCode=1})
