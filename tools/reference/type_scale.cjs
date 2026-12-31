const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['type_scale.jsx'],bundle:true,write:false}).outputFiles[0].text
function inspect(){
  return [...document.querySelectorAll('.fui-Text')].map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    const css=getComputedStyle(el)
    return {name:el.id,box:[x,y,width,height],fontSize:parseFloat(css.fontSize),
      fontWeight:Number(css.fontWeight),lineHeight:parseFloat(css.lineHeight),fontFamily:css.fontFamily}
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
    assert.equal(rows.length,18)
    assert.equal(new Set(rows.map(row=>row.name)).size,18)
    const hashes=await capture(page,root+'/'+key+'-'+mode+'.png',{frozen:true})
    states.push({mode,rows,actions,hashes})
  }
  const outside={pointerMove:[1,1]}
  const click=([x,y,w,h])=>{
    const p=[x+w/2,y+h/2]
    return [{pointerMove:p},{pointerDown:p},{pointerUp:p},outside]
  }
  await shot('standard',[outside])
  for(const mode of ['custom','restore']){
    const {x,y,width,height}=await page.locator('button').boundingBox()
    assert(y+height<=680)
    await shot(mode,click([x,y,width,height]))
  }
  assert.deepEqual(states[0].rows,states.at(-1).rows)
  return states
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/type-scale-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:480,height:680},colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#Display')
      const states=await record(page,key,root)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
