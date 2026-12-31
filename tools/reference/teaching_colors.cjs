const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['teaching_colors.jsx'],bundle:true,write:false}).outputFiles[0].text
function inspect(){
  return ['Tips','Dismiss','Steps','A','B','Try it','Later'].map(name=>{
    const el=document.querySelector('[aria-label="'+name+'"]')||[...document.querySelectorAll('button')].find(b=>b.textContent===name)
    const {x,y,width,height}=el.getBoundingClientRect()
    const css=getComputedStyle(el)
    return {name,box:[x,y,width,height],color:css.color,background:css.backgroundColor,border:css.borderColor,
      hover:el.matches(':hover'),pressed:el.matches(':active')}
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
  let p
  for(const prefix of ['base','custom']){
    const open=click([188,216,80,32])
    await shot(prefix,prefix==='base'?open:[{pointerUp:p},outside,...click([172,272,112,32]),...open])
    const [x,y,w,h]=states.at(-1).rows[5].box
    p=[x+w/2,y+h/2]
    await shot(prefix+'Hover',[{pointerMove:p}])
    await shot(prefix+'Press',[{pointerDown:p}])
  }
  return states
}
async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/teaching-colors-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:456,height:344},colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Button')
      const states=await record(page,key,root)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
