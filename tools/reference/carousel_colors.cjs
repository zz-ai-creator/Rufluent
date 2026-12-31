const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['carousel_colors.jsx'],bundle:true,write:false}).outputFiles[0].text
function inspect(){
  return ['Rotate','Pages','First','Second','Steps','A','B'].map(name=>{
    const el=document.querySelector('[aria-label="'+name+'"]')
    const {x,y,width,height}=el.getBoundingClientRect()
    const css=getComputedStyle(el)
    return {name,box:[x,y,width,height],pressed:el.getAttribute('aria-pressed'),selected:el.getAttribute('aria-selected'),
      background:css.backgroundColor,color:css.color}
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
  const click=([x,y,w,h])=>{
    const p=[x+w/2,y+h/2]
    return [{pointerMove:p},{pointerDown:p},{pointerUp:p},outside]
  }
  const theme=click([20,20,112,32])
  await shot('rest',[outside])
  const play=click(states[0].rows[0].box)
  await shot('playing',play)
  await shot('customPlaying',theme)
  await shot('custom',play)
  await shot('next',click(states.at(-1).rows.at(-1).box))
  await shot('restore',[...click(states.at(-1).rows.at(-2).box),...theme])
  assert.deepEqual(states[0].rows,states.at(-1).rows)
  return states
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/carousel-colors-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:320,height:224},colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('[aria-label="B"]')
      const states=await record(page,key,root)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
