const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  entryPoints:['card_corners.jsx'],bundle:true,write:false,
}).outputFiles[0].text
const viewport = {width:928,height:556}

async function measure(page, root, key) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>window.dark=dark,key.startsWith('dark'))
  await page.addScriptTag({content:code})
  await page.waitForSelector('.fui-CardPreview__logo')
  const states=[]
  for(const dir of ['ltr','rtl','ltr']){
    const action=states.length?'Enter':'Tab'
    await page.keyboard.press(action)
    await page.waitForFunction(d=>document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir===d,dir)
    const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
    const state=await page.evaluate(()=>{
      const box=node=>{
        const {x,y,width,height}=node.getBoundingClientRect()
        return [x,y,width,height]
      }
      const columns=Array.from(document.querySelectorAll('[data-column]'),column=>
        Array.from(column.children,card=>{
          const action=card.querySelector('.fui-Card__floatingAction')
          const button=action?.querySelector('button')
          const preview=card.querySelector('.fui-CardPreview')
          const logo=preview.querySelector('.fui-CardPreview__logo')
          const row={name:card.getAttribute('aria-label'),dir:getComputedStyle(card).direction,
            boxes:{card:box(card),preview:box(preview),logo:box(logo)}}
          if(button){
            row.action=button.textContent
            row.boxes.action=box(action)
            row.boxes.button=box(button)
            const [x,y,w,h]=row.boxes.button
            row.hit=button.contains(document.elementFromPoint(x+w/2,y+h/2))
          }
          return row
        }))
      return {columns,focus:document.activeElement.textContent}
    })
    assert.equal(state.focus,'Reverse')
    states.push({...state,dir,hashes,action})
  }
  assert.deepEqual(states[0].columns,states[2].columns)
  assert.deepEqual(states[0].hashes,states[2].hashes)
  return states
}

async function run(){
  const root=fs.mkdtempSync('../../target/rust/card-corners-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport,deviceScaleFactor:scale,reducedMotion:'reduce'})
      try{
        const states=await measure(page,root,key)
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),
          viewport,theme,scale,states},null,2))
        console.log(key,states.length)
      }finally{await page.close()}
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
