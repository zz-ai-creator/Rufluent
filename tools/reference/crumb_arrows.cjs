const fs=require('node:fs')
const {chromium}=require('playwright-core')
const rtl=process.argv.includes('--rtl')
const code=require('esbuild').buildSync({stdin:{contents:`
import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Breadcrumb,BreadcrumbItem,BreadcrumbButton,BreadcrumbDivider,webLightTheme} from '@fluentui/react-components'
createRoot(document.body).render(<FluentProvider theme={webLightTheme} dir={window.rtl?'rtl':'ltr'}><button>Before</button>
<Breadcrumb focusMode="arrow">
  <BreadcrumbItem><BreadcrumbButton>Root</BreadcrumbButton></BreadcrumbItem>
  <BreadcrumbDivider/>
  <BreadcrumbItem><BreadcrumbButton disabled>Locked</BreadcrumbButton></BreadcrumbItem>
  <BreadcrumbDivider/>
  <BreadcrumbItem><BreadcrumbButton>Folder</BreadcrumbButton></BreadcrumbItem>
  <BreadcrumbDivider/>
  <BreadcrumbItem><BreadcrumbButton current>Page</BreadcrumbButton></BreadcrumbItem>
</Breadcrumb><button>After</button></FluentProvider>)`,loader:'jsx',resolveDir:process.cwd()},write:false,bundle:true}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/crumb-arrows-web-')
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const p=await browser.newPage()
    await p.setContent('<!doctype html><body>')
    await p.evaluate(r=>window.rtl=r,rtl)
    await p.addScriptTag({content:code})
    await p.waitForSelector('nav')
    await p.evaluate(()=>document.fonts.ready)
    const steps=[]
    for(const key of 'Tab Tab ArrowRight ArrowDown ArrowRight ArrowRight ArrowLeft Home End ArrowLeft Tab Shift+Tab Shift+Tab Tab'.split(' ')){
      await p.keyboard.press(key)
      await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))))
      steps.push({key,focus:await p.evaluate(()=>document.activeElement.textContent)})
    }
    console.log(root,steps)
    fs.writeFileSync(root+'/steps.json',JSON.stringify(steps,null,2))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
