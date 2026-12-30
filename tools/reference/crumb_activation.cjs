const assert=require('node:assert/strict')
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({stdin:{contents:`
import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Breadcrumb,BreadcrumbItem,BreadcrumbButton,webLightTheme} from '@fluentui/react-components'
window.activations=[]
function link(label,current=false) {
  return <BreadcrumbItem key={label}><BreadcrumbButton href={'#'+label} current={current} onClick={e=>{
    e.preventDefault()
    window.activations.push({name:label,type:e.nativeEvent.type,tag:e.currentTarget.tagName})
  }}>{label}</BreadcrumbButton></BreadcrumbItem>
}
createRoot(document.body).render(<FluentProvider theme={webLightTheme}>
  <Breadcrumb>{link('Home')}{['First','Second','Third'].map(label=>link(label,true))}</Breadcrumb>
  <div onKeyUpCapture={event=>event.preventDefault()}>
    <Breadcrumb aria-label="Cancelled">{link('Blocked')}</Breadcrumb>
  </div>
</FluentProvider>)`,loader:'jsx',resolveDir:process.cwd()},write:false,bundle:true}).outputFiles[0].text
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage({viewport:{width:460,height:160}})
    await page.setContent('<!doctype html><body style="margin:0">')
    await page.addScriptTag({content:code})
    await page.waitForSelector('nav')
    await page.evaluate(()=>document.fonts.ready)
    const steps=JSON.parse(fs.readFileSync('../../examples/breadcrumbs/activation.json'))
    const trace=[]
    const targets=['First','Second','Third']
    for(const step of steps){
      if(step.key)await page.keyboard.press(step.key)
      if(step.keyDown)await page.keyboard.down(step.keyDown)
      if(step.keyUp)await page.keyboard.up(step.keyUp)
      if(step.pointerMove)await page.mouse.move(...step.pointerMove)
      if(step.pointerDown){
        const name=await page.evaluate(([x,y])=>document.elementFromPoint(x,y).closest('a').textContent,step.pointerDown)
        assert.equal(name,targets.shift())
        await page.mouse.down()
      }
      if(step.pointerUp)await page.mouse.up()
      const state=await page.evaluate(()=>({focus:document.activeElement.textContent,events:window.activations}))
      if(step.assertFocused)assert.equal(state.focus,step.assertFocused)
      if(step.assertVisible)assert.equal('History '+'A'.repeat(state.events.length)+'.',step.assertVisible)
      trace.push({...step,...state})
    }
    assert.equal(targets.length,0)
    assert.deepEqual(trace.at(-1).events,[{name:'Home',type:'click',tag:'A'}])
    const root=fs.mkdtempSync('../../target/rust/crumb-activation-web-')
    fs.writeFileSync(root+'/trace.json',JSON.stringify({version,browser:browser.version(),trace},null,2))
    console.log(root,trace.length)
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
