const fs = require('node:fs')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const script = require('esbuild').buildSync({
  stdin:{ loader:'jsx', resolveDir:process.cwd(), contents:`
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {Badge,Tag,Persona,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
    const theme = window.dark ? webDarkTheme : webLightTheme
    const custom = {...theme,fontFamilyBase:'Arial',
      fontSizeBase100:'11px',lineHeightBase100:'14px',fontSizeBase200:'13px',lineHeightBase200:'16px',
      fontSizeBase300:'15px',lineHeightBase300:'22px',
      fontSizeBase400:'17px',lineHeightBase400:'24px'}
    createRoot(document.querySelector('#app')).render(
      <FluentProvider theme={theme} style={{display:'flex',gap:32,padding:16,alignItems:'flex-start',height:364,boxSizing:'border-box'}}>
        {[theme,custom].map((t,i)=><FluentProvider key={i} theme={t}
          style={{display:'flex',flexDirection:'column',alignItems:'flex-start',width:238,gap:10}}>
          <Badge size="small">New</Badge><Badge>Active</Badge>
          <Tag size="extra-small">Red</Tag><Tag size="small">Green</Tag><Tag>Blue</Tag>
          <Tag secondaryText="City">Berlin</Tag>
          <Persona name="Ada Cole" secondaryText="Account"/>
          <Persona name="Emily Roe" size="large" secondaryText="Reports"/>
        </FluentProvider>)}
      </FluentProvider>)
  ` }, bundle:true,write:false
}).outputFiles[0].text
async function run() {
  const root = fs.mkdtempSync('../../target/rust/identity-type-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const page = await browser.newPage({offline:true,viewport:{width:540,height:364},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v,theme==='dark')
      await page.addScriptTag({content:script})
      await page.waitForSelector('.fui-Persona',{timeout:5000})
      await settle(page)
      const rows=await page.evaluate(()=>Array.from(document.querySelectorAll('.fui-Badge,.fui-Tag,.fui-Persona,.fui-Avatar,.fui-Persona__primaryText,.fui-Persona__secondaryText,.fui-Tag__primaryText,.fui-Tag__secondaryText'),n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        const {fontWeight,fontFamily,fontSize,lineHeight}=getComputedStyle(n)
        return {x,y,width,height,role:n.classList[0],fontWeight,fontFamily,fontSize,lineHeight,label:n.textContent}
      }))
      const hashes=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),theme,scale,rows,hashes}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
