const fs = require('node:fs')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const script = require('esbuild').buildSync({
  stdin:{loader:'jsx',resolveDir:__dirname,contents:`
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {Button,Field,FluentProvider,Combobox,Option,Textarea,
      webLightTheme,webDarkTheme} from '@fluentui/react-components'
    import {Gallery,Section,ThemePreview} from './gallery-layout.jsx'
    const row={display:'flex',gap:12,alignItems:'center'}
    function Example(){
      const [contrast,setContrast]=React.useState(false)
      return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
        <Gallery>
          <Section>
            <div style={row}>
              <Button appearance="primary" icon={<svg width="1em" height="1em" viewBox="0 0 20 20">
                <path fill="currentColor" d="M9 3H11V9H17V11H11V17H9V11H3V9H9Z"/></svg>}>Primary</Button>
              <Button>Secondary</Button>
              <Button appearance="outline" id="outline">Outline</Button>
            </div>
            <div style={row}>
              <Button appearance="primary" id="saveName">Save</Button>
              <Button>Reset</Button>
            </div>
            <Field label="Summary" orientation="horizontal" hint="Optional">
              <Textarea aria-label="Summary" placeholder="Describe the project"/>
            </Field>
            <div style={{display:'flex'}}>
              <Combobox aria-label="Label color" placeholder="Choose a color" defaultValue="Denim">
                <Option>Amber</Option><Option>Blue</Option><Option>Denim</Option>
              </Combobox>
            </div>
          </Section>
          <ThemePreview contrast={contrast} id="contrast" onClick={()=>setContrast(true)}/>
        </Gallery>
      </FluentProvider>
    }
    createRoot(document.querySelector('#app')).render(<Example/>)
  `},bundle:true,write:false
}).outputFiles[0].text

async function run(){
  const root=fs.mkdtempSync('../../target/rust/form-rows-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({offline:true,viewport:{width:880,height:528},
        deviceScaleFactor:scale,reducedMotion:'reduce',locale:'en-US'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v,theme==='dark')
      await page.addScriptTag({content:script})
      await page.waitForSelector('#contrast',{timeout:5000})
      await page.addStyleTag({content:'#app > .fui-FluentProvider > div {min-height:100vh}'})
      await settle(page)
      for(const state of ['rest','outline','saveName','contrast']){
        if(state==='outline'){
          await page.keyboard.press('Tab')
          await page.keyboard.press('Enter')
          await page.focus('#outline')
        }else if(state==='saveName'){
          await page.keyboard.press('Tab')
          await page.keyboard.press('Space')
        }else if(state==='contrast'){
          await page.locator('#contrast').evaluate(n=>{n.focus();n.click()})
        }
        await settle(page)
        const rows=await page.evaluate(()=>Array.from(document.querySelectorAll(
          '.fui-Button,.fui-Textarea,.fui-Combobox'),n=>{
          const {x,y,width,height}=n.getBoundingClientRect()
          const el=n.querySelector('input,textarea')||n
          const {fontWeight,fontFamily,fontSize,lineHeight}=getComputedStyle(el)
          const role=[...n.classList].find(c=>c.startsWith('fui-'))
          return {x,y,width,height,role,fontWeight,fontFamily,fontSize,lineHeight,
            label:el.getAttribute('aria-label')||n.textContent,focused:el===document.activeElement}
        }))
        const file=root+'/'+theme+'-'+scale+'-'+state
        const hashes=await capture(page,file+'.png',{store:root+'/frames'})
        fs.writeFileSync(file+'.json',JSON.stringify({version,chrome:browser.version(),theme,scale,state,rows,hashes}))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
