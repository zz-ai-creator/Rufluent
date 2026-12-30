const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['carousel.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/carousel-clock-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:440,height:420},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
      await page.clock.pauseAt(new Date('2026-01-01T00:01:00Z'))
      await page.evaluate(dark=>Object.assign(window,{dark,autoplay:true}),theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('[aria-label="Rotate"]')
      const states=[]
      for(const action of [128,'Tab','Tab','Space',3999,1,3999,1,[120,150],4500,[420,400],3999,1,'Enter',4100]){
        if(typeof action==='number')await page.clock.runFor(action)
        else if(typeof action==='string')await page.keyboard.press(action)
        else await page.mouse.move(...action)
        const state=await page.evaluate(()=>({
          history:document.querySelector('#log').textContent,
          pressed:document.querySelector('[aria-label=Rotate]').getAttribute('aria-pressed'),
          focus:document.activeElement.getAttribute('aria-label')??(document.activeElement===document.body?null:document.activeElement.textContent)
        }))
        states.push({action,...state})
      }
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({browser:browser.version(),version,states}))
      console.log(theme,scale,states.map(s=>s.history.slice(8)).join(' '))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
