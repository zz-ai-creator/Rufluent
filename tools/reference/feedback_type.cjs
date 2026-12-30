const fs = require('node:fs')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const script = require('esbuild').buildSync({
  stdin:{ loader:'jsx', resolveDir:__dirname, contents:`
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {MessageBar,MessageBarBody,MessageBarTitle,Toast,ToastTitle,ToastBody,Spinner,
      FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
    const theme = window.dark ? webDarkTheme : webLightTheme
    const custom = {...theme,fontFamilyBase:'Arial',
      fontSizeBase200:'14px',lineHeightBase200:'18px',
      fontSizeBase300:'16px',lineHeightBase300:'24px',
      fontSizeBase400:'18px',lineHeightBase400:'26px',
      fontSizeBase500:'22px',lineHeightBase500:'30px'}
    createRoot(document.querySelector('#app')).render(
      <FluentProvider theme={theme} style={{display:'flex',gap:36,padding:16,height:392,boxSizing:'border-box'}}>
        {[theme,custom].map((t,i)=><FluentProvider key={i} theme={t}
          style={{display:'flex',flexDirection:'column',width:312,gap:24}}>
          <MessageBar icon={null}>
            <MessageBarBody><MessageBarTitle>Sync</MessageBarTitle>Ready</MessageBarBody>
          </MessageBar>
          <Toast>
            <ToastTitle>Connected</ToastTitle>
            <ToastBody subtitle="Just now">Files saved</ToastBody>
          </Toast>
          <Spinner size="small" label="Reading"/>
          <Spinner size="medium" label="Loading"/>
          <Spinner size="huge" label="Checking"/>
        </FluentProvider>)}
      </FluentProvider>)
  ` }, bundle:true,write:false
}).outputFiles[0].text
async function run() {
  const root = fs.mkdtempSync('../../target/rust/feedback-type-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const page = await browser.newPage({offline:true,viewport:{width:692,height:392},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v,theme==='dark')
      await page.addScriptTag({content:script})
      await page.waitForSelector('.fui-Spinner__label',{timeout:5000})
      await settle(page)
      await page.evaluate(async () => {
        const rings=document.getAnimations().filter(a=>a.effect.getTiming().iterations===Infinity)
        if (!rings.length) throw Error('No active spinner')
        for (const a of rings) { a.pause(); a.currentTime=0 }
        await Promise.all(rings.map(a=>a.ready))
      })
      const rows=await page.evaluate(()=>Array.from(document.querySelectorAll(
        '.fui-MessageBar,.fui-MessageBarBody,.fui-Toast,.fui-ToastTitle,.fui-ToastBody,'+
        '.fui-ToastBody__subtitle,.fui-Spinner,.fui-Spinner__label'),n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        const {fontWeight,fontFamily,fontSize,lineHeight}=getComputedStyle(n)
        return {x,y,width,height,role:n.classList[0],fontWeight,fontFamily,fontSize,lineHeight,label:n.getAttribute('aria-label')||n.textContent}
      }))
      const hashes=await capture(page,root+'/'+key+'.png',{frozen:true,store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),theme,scale,rows,hashes}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
