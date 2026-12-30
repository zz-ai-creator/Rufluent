const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const assert = require('node:assert/strict')
const limits = process.argv.includes('--limits')
const drags = limits ? [[20,16],[-32,-32],[20,268],[-12,-16],[-24,-260]] : [[20,16]]
const flexible = limits || process.argv.includes('--flex')
const modes = ['none','horizontal','vertical','both']
const code = require('esbuild').buildSync({stdin:{loader:'jsx',resolveDir:process.cwd(),contents:`
import React from 'react'
import {createRoot} from 'react-dom/client'
import {Textarea,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
createRoot(document.body.appendChild(document.createElement('div'))).render(
 <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
   style={{height:'100vh'}}>
  {window.sizes.map(size=><div key={size}
    style={{display:'flex',gap:40,padding:16,height:window.limits?360:128,boxSizing:'border-box'}}>
    {window.modes.map(mode=><div key={mode}><Textarea resize={mode} size={size}
      aria-label={window.limits?size+'-'+mode:mode}
      root={{style:window.flexible ? {minWidth:200} : {width:160}}}/></div>)}
  </div>)}
 </FluentProvider>)
`},bundle:true,minify:true,write:false}).outputFiles[0].text
async function main(){
 const browser=await chromium.launch({channel:'chrome',headless:true})
 const root=fs.mkdtempSync('../../target/rust/textarea-resize-web-')
 console.log(root)
 const version=require('./node_modules/@fluentui/react-components/package.json').version
 try{
  assert.equal(version,'9.75.0')
  for(const theme of ['light','dark'])for(const scale of [1,2]){
   const key=theme+'-'+scale
   const page=await browser.newPage({viewport:{width:flexible?1016:816,height:limits?1080:128},deviceScaleFactor:scale,reducedMotion:'reduce'})
   await page.setContent('<!doctype html><body style="margin:0">')
   const sizes=limits?['small','medium','large']:['medium']
   await page.evaluate(args=>Object.assign(window,args),{dark:theme==='dark',modes,flexible,limits,sizes})
   await page.addScriptTag({content:code})
   await page.waitForSelector('textarea')
   const states=[]
   for(let i=0;i<=drags.length;i++){
    const fields=await page.locator('textarea').evaluateAll(nodes=>nodes.map(el=>{
     const {x,y,width,height}=el.getBoundingClientRect()
     return {label:el.getAttribute('aria-label'),mode:getComputedStyle(el).resize,bounds:[x,y,width,height]}
    }))
    assert.deepEqual(fields.map(e=>e.mode),sizes.flatMap(()=>modes))
    const frames=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
    states.push({fields,frames})
    if(i<drags.length){
     const [dx,dy]=drags[i]
     for(const {bounds:[x,y,w,h]} of (flexible ? [...fields].reverse() : fields)){
      await page.mouse.move(x+w-4,y+h-4)
      await page.mouse.down()
      await page.mouse.move(x+w-4+dx,Math.max(4,y+h-4+dy))
      await page.mouse.up()
     }
     await page.mouse.click(4,4)
     await page.waitForTimeout(250)
    }
   }
   fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,flexible,limits,drags,browser:browser.version(),states}))
   await page.close()
  }
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
