const fs = require('node:fs')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const script = require('esbuild').buildSync({
  stdin:{ loader:'jsx', resolveDir:process.cwd(), contents:`
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {Label,Divider,NavSectionHeader,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
    const theme = window.dark ? webDarkTheme : webLightTheme
    const custom = {...theme,fontFamilyBase:'Arial',
      fontSizeBase200:'14px',lineHeightBase200:'20px',
      fontSizeBase300:'16px',lineHeightBase300:'24px',
      fontSizeBase400:'18px',lineHeightBase400:'26px'}
    createRoot(document.querySelector('#app')).render(
      <FluentProvider theme={theme} style={{display:'flex',gap:32,padding:16,alignItems:'flex-start',height:244,boxSizing:'border-box'}}>
        {[theme,custom].map((t,i)=><FluentProvider key={i} theme={t}
          style={{display:'flex',flexDirection:'column',alignItems:'flex-start',width:238,gap:10}}>
          <Label size="small">Secondary</Label><Label>Account</Label><Label size="large">Settings</Label>
          <Divider>Options</Divider><NavSectionHeader>Shortcuts</NavSectionHeader>
          {i===1 && <FluentProvider theme={theme}><Label>Restored</Label></FluentProvider>}
        </FluentProvider>)}
      </FluentProvider>)
  ` }, bundle:true,write:false
}).outputFiles[0].text
async function run() {
  const root = fs.mkdtempSync('../../target/rust/label-type-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const page = await browser.newPage({offline:true,viewport:{width:540,height:244},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v,theme==='dark')
      await page.addScriptTag({content:script})
      await page.waitForSelector('.fui-NavSectionHeader',{timeout:5000})
      await settle(page)
      const rows=await page.evaluate(()=>Array.from(document.querySelectorAll('.fui-Label,.fui-Divider,.fui-NavSectionHeader'),n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        const {fontFamily,fontSize,lineHeight}=getComputedStyle(n)
        return {x,y,width,height,fontFamily,fontSize,lineHeight,label:n.textContent}
      }))
      const hashes=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),theme,scale,rows,hashes}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
