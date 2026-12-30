const fs = require('node:fs')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const script = require('esbuild').buildSync({
  stdin:{ loader:'jsx', resolveDir:__dirname, contents:`
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {FluentProvider,Card,CardHeader,CardFooter,Button,Body1Strong,Body1,
      webLightTheme,webDarkTheme} from '@fluentui/react-components'
    const theme = window.dark ? webDarkTheme : webLightTheme
    createRoot(document.querySelector('#app')).render(
      <FluentProvider theme={theme} style={{display:'flex',flexDirection:'column',gap:24,padding:24,height:432,boxSizing:'border-box'}}>
        <Card aria-label="Launch brief">
          <CardHeader header={<Body1Strong>Quarterly report</Body1Strong>} description={<Body1>Finance team</Body1>}
            action={<Button>View report</Button>}/>
          <CardFooter action={<Button>Share report</Button>}>
            <Button appearance="primary">Save report</Button>
          </CardFooter>
        </Card>
        <Card aria-label="Files">
          <CardHeader image={<div style={{width:36,height:36,background:'#008272'}}/>}
            header={<Body1Strong>Project</Body1Strong>} description={<Body1>Updated today</Body1>}
            action={<Button>Open</Button>}/>
        </Card>
        <Card aria-label="Summary">
          <CardHeader header={<Body1Strong>Roadmap</Body1Strong>} action={<Button>Download report</Button>}/>
        </Card>
        <Card aria-label="Details">
          <CardHeader header={<Body1Strong>Release plan</Body1Strong>} description={<Body1>Approved</Body1>}/>
        </Card>
      </FluentProvider>)
  ` }, bundle:true,write:false
}).outputFiles[0].text
async function run() {
  const root = fs.mkdtempSync('../../target/rust/card-header-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const page = await browser.newPage({offline:true,viewport:{width:644,height:432},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v,theme==='dark')
      await page.addScriptTag({content:script})
      await page.waitForSelector('.fui-CardFooter',{timeout:5000})
      await settle(page)
      const rows=await page.evaluate(()=>Array.from(document.querySelectorAll(
        '.fui-Card,.fui-CardHeader,.fui-CardHeader__header,.fui-CardHeader__description,.fui-CardFooter,.fui-Button'),n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        const {fontWeight,fontFamily,fontSize,lineHeight}=getComputedStyle(n)
        const role = [...n.classList].find(c=>c.startsWith('fui-'))
        return {x,y,width,height,role,fontWeight,fontFamily,fontSize,lineHeight,label:n.getAttribute('aria-label')||n.textContent}
      }))
      const hashes=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),theme,scale,rows,hashes}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
