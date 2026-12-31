const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['theme_rings.jsx'],bundle:true,write:false}).outputFiles[0].text
function inspect(){
  const items=[...document.querySelectorAll('.fui-AvatarGroup .fui-Avatar,.fui-AvatarGroup button,.fui-ColorSlider__thumb')]
  return items.map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    const group=el.closest('.fui-AvatarGroup')
    const name=group?group.getAttribute('aria-label')+' '+(el.tagName==='BUTTON'?'More':el.getAttribute('aria-label')):'Hue'
    return {name,box:[x,y,width,height],shadow:getComputedStyle(el).boxShadow,border:getComputedStyle(el,'::before').borderColor}
  })
}
async function record(page,key,root){
  const states=[]
  async function shot(mode,actions){
    for(const step of actions){
      if(step.pointerMove) await page.mouse.move(...step.pointerMove)
      if(step.pointerDown) await page.mouse.down()
      if(step.pointerUp) await page.mouse.up()
    }
    await settle(page)
    const rows=await page.evaluate(inspect)
    assert.equal(rows.length,7)
    assert.equal(new Set(rows.map(row=>row.name)).size,7)
    const hashes=await capture(page,root+'/'+key+'-'+mode+'.png',{frozen:true})
    states.push({mode,rows,actions,hashes})
  }
  const outside={pointerMove:[1,1]}
  await shot('custom',[outside])
  const toggle=[{pointerMove:[64,32]},{pointerDown:[64,32]},{pointerUp:[64,32]},outside]
  await shot('standard',toggle)
  await shot('restore',toggle)
  assert.deepEqual(states[0].rows,states.at(-1).rows)
  return states
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/theme-rings-web-')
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
      await page.waitForSelector('.fui-ColorSlider__thumb')
      const states=await record(page,key,root)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
