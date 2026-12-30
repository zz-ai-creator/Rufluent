const fs = require('node:fs')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const script = require('esbuild').buildSync({
  stdin:{ loader:'jsx', resolveDir:__dirname, contents:`
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {Field,Select,TagPicker,TagPickerControl,TagPickerGroup,TagPickerButton,TagPickerList,
      TagPickerOption,Link,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
    const theme = window.dark ? webDarkTheme : webLightTheme
    const custom = {...theme,fontFamilyBase:'Arial',
      fontSizeBase200:'14px',lineHeightBase200:'18px',
      fontSizeBase300:'16px',lineHeightBase300:'24px',
      fontSizeBase400:'18px',lineHeightBase400:'26px'}
    const row = {display:'flex',alignItems:'flex-start',height:32}
    createRoot(document.querySelector('#app')).render(
      <FluentProvider theme={theme} style={{display:'flex',gap:36,padding:16,height:430,boxSizing:'border-box'}}>
        {[theme,custom].map((t,i)=><FluentProvider key={i} theme={t}
          style={{display:'flex',flexDirection:'column',width:280,gap:12}}>
          <Field label="Format" hint="Choose one">
            <Select aria-label="Format" defaultValue="pdf"><option value="pdf">Document</option></Select>
          </Field>
          <Select aria-label="Small" size="small" defaultValue="pdf"><option value="pdf">Preview</option></Select>
          <Select aria-label="Large" size="large" defaultValue="pdf"><option value="pdf">Report</option></Select>
          {['medium','large','extra-large'].map((size,k)=>
            <TagPicker size={size} key={size}>
              <TagPickerControl aria-label={'People '+k}>
                <TagPickerGroup aria-label="Chosen"/>
                <TagPickerButton aria-label={'People '+k} placeholder={['Invite','Search','Assign'][k]}/>
              </TagPickerControl>
              <TagPickerList><TagPickerOption value="A">Amber</TagPickerOption></TagPickerList>
            </TagPicker>)}
          <div style={row}><Link href="#help">Help</Link></div>
          <div style={row}><Link>Details</Link></div>
        </FluentProvider>)}
      </FluentProvider>)
  ` }, bundle:true,write:false
}).outputFiles[0].text
async function run() {
  const root = fs.mkdtempSync('../../target/rust/form-type-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const page = await browser.newPage({offline:true,viewport:{width:628,height:430},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v,theme==='dark')
      await page.addScriptTag({content:script})
      await page.waitForSelector('.fui-TagPickerButton',{timeout:5000})
      await settle(page)
      const rows=await page.evaluate(()=>Array.from(document.querySelectorAll(
        '.fui-Field,.fui-Field__hint,select,.fui-TagPickerControl,.fui-TagPickerButton,.fui-Link'),n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        const {fontWeight,fontFamily,fontSize,lineHeight}=getComputedStyle(n)
        return {x,y,width,height,role:n.localName==='select'?'select':n.classList[0],fontWeight,fontFamily,fontSize,lineHeight,label:n.getAttribute('aria-label')||n.textContent}
      }))
      const hashes=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),theme,scale,rows,hashes}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
