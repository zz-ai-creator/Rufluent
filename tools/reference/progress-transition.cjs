const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['progress-transition.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/transition-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]) for(const motion of ['no-preference','reduce']){
      const key=theme+'-'+scale+'-'+motion
      const page=await browser.newPage({viewport:{width:554,height:12},deviceScaleFactor:scale,reducedMotion:motion})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.evaluate(async()=>{
        const bar=document.querySelector('.fui-ProgressBar__bar')
        bar.getBoundingClientRect()
        window.renderGoal(2)
        const [a]=bar.getAnimations()
        if(!a||a.transitionProperty!=='width'||a.effect.getTiming().duration!==300) throw Error('Missing width transition')
        a.pause()
        a.currentTime=0
        await a.ready
        window.motion=a
      })
      for(const time of [0,50,100,150,200,250,300,'reset']){
        const width=await page.evaluate(t=>{
          if(t==='reset') window.renderGoal(0)
          else window.motion.currentTime=t
          return document.querySelector('.fui-ProgressBar__bar').getBoundingClientRect().width
        },time)
        const path=root+'/'+key+'-'+time
        const frames=await capture(page,path+'.png',{frozen:true,store:root+'/frames'})
        fs.writeFileSync(path+'.json',JSON.stringify({version,browser:browser.version(),frames,width},null,2))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
