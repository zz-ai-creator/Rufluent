// Move only the history line to test partial raster bounds on a stationary swatch.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['swatches.jsx'],bundle:true,write:false}).outputFiles[0].text

async function read(page){
  return page.evaluate(()=>{
    const target=document.querySelector('[aria-label="Mint large"]')
    const log=document.querySelector('#log')
    const {x,y,width,height}=target.getBoundingClientRect()
    const {backgroundColor,border,borderRadius}=getComputedStyle(target)
    return {box:{x,y,width,height},backgroundColor,border,borderRadius,
      log:log.textContent,right:log.getBoundingClientRect().right,
      focus:document.activeElement.getAttribute('aria-label'),markup:target.outerHTML}
  })
}

async function run(){
  const root=fs.mkdtempSync('../../target/rust/swatch-damage-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const rows=[]
    for(const theme of ['light','dark']){
      const options={offline:true,locale:'en-US',viewport:{width:480,height:520},
        deviceScaleFactor:1,reducedMotion:'reduce'}
      for(const dx of [-60,-20,-8,-4,0,4,8,12,16,20,24,32]){
        const page=await browser.newPage(options)
        await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
        await page.evaluate(dark=>Object.assign(window,{dark,grid:false,sizes:true}),theme==='dark')
        await page.addScriptTag({content:code})
        await page.waitForSelector('.fui-SwatchPicker')
        await page.addStyleTag({content:`#log{position:relative;left:${dx}px}`})
        const frames=[]
        for(const [index,key] of ['start','Tab','Tab','ArrowRight','Enter'].entries()){
          if(index) await page.keyboard.press(key)
          await settle(page)
          if(index<3){await page.screenshot({caret:'initial'});continue}
          const file=theme+'-'+dx+'-'+index+'.png'
          const hashes=await capture(page,root+'/'+file,{store:root+'/frames',caret:'initial'})
          frames.push({file,hashes,...await read(page)})
        }
        rows.push({theme,dx,frames})
        await page.close()
      }
      const page=await browser.newPage(options)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>Object.assign(window,{dark,grid:false,sizes:true}),theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-SwatchPicker')
      await page.addStyleTag({content:'[aria-label="Mint large"]{border:none!important}'})
      const file=theme+'-borderless.png'
      const hashes=await capture(page,root+'/'+file,{store:root+'/frames',caret:'initial'})
      fs.writeFileSync(root+'/'+theme+'.json',JSON.stringify({file,hashes,...await read(page)}))
      await page.close()
    }
    fs.writeFileSync(root+'/rows.json',JSON.stringify({version,browser:browser.version(),rows},null,2))
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
