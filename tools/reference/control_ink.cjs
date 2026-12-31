const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['control_ink.jsx'],bundle:true,write:false}).outputFiles[0].text
function inspect(){
  const items=[...document.querySelectorAll('.fui-AccordionHeader__button,.fui-InfoButton,.fui-TagPickerControl__expandIcon')]
  return items.map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    const name=el.classList.contains('fui-TagPickerControl__expandIcon')?'Arrow':el.getAttribute('aria-label')||el.innerText
    return {name,box:[x,y,width,height],color:getComputedStyle(el).color,hover:el.matches(':hover'),active:el.matches(':active')}
  })
}
async function record(page,key,root){
  const states=[]
  async function shot(mode,actions){
    for(const step of actions){
      if(step.pointerMove) await page.mouse.move(...step.pointerMove)
      if(step.pointerDown) await page.mouse.down()
      if(step.pointerUp) await page.mouse.up()
      if(step.key) await page.keyboard.press(step.key)
    }
    await settle(page)
    const rows=await page.evaluate(inspect)
    assert.equal(rows.length,4)
    assert.equal(new Set(rows.map(row=>row.name)).size,4)
    const hashes=await capture(page,root+'/'+key+'-'+mode+'.png',{frozen:true})
    states.push({mode,rows,actions,hashes})
  }
  const outside={pointerMove:[1,1]}
  await shot('custom',[outside])
  const info=states[0].rows.find(row=>row.name==='Details')
  const [x,y,w,h]=info.box
  const p=[Math.floor(x+w/2),Math.floor(y+h/2)]
  await shot('hover',[{pointerMove:p}])
  await shot('pressed',[{pointerDown:p}])
  assert(states[1].rows.find(row=>row.name==='Details').hover)
  assert(states[2].rows.find(row=>row.name==='Details').active)
  const release=[outside,{pointerUp:[1,1]}]
  const toggle=[{pointerMove:[64,32]},{pointerDown:[64,32]},{pointerUp:[64,32]},outside]
  await shot('standard',[...release,...toggle])
  await shot('restore',toggle)
  assert.deepEqual(states[0].rows,states.at(-1).rows)
  return states
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/control-ink-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:384,height:272},colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-TagPickerControl')
      const states=await record(page,key,root)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
